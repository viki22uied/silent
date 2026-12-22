"""Dashboard API: upload a model with old and new data, then compare them.

Pickle files can run code when they are opened. Only upload models you trust.
The server listens on this computer only, and refuses uploads from other sites.
"""

import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import joblib
import numpy as np
import pandas as pd
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, f1_score, mean_absolute_error, precision_score,
                             r2_score, recall_score, roc_auc_score)
from starlette.concurrency import run_in_threadpool

try:
    from .datadog_logger import DatadogLogger
    from .drift_detector import DriftDetector
except ImportError:
    from datadog_logger import DatadogLogger
    from drift_detector import DriftDetector

load_dotenv()
log = logging.getLogger("dashboard")
ROOT = Path(__file__).resolve().parent.parent
STORE = Path(os.getenv("RESULTS_DIR", ROOT / "test_results"))
MODEL_TYPES = {".pkl", ".pickle", ".joblib"}
MAX_BYTES = 100 * 1024 * 1024
MIN_ROWS = 30

app = FastAPI(title="Model Monitoring Dashboard", version="3.0.0")
datadog = DatadogLogger()


@app.middleware("http")
async def same_site_only(request: Request, call_next):
    origin = request.headers.get("origin")
    if request.method == "POST" and origin and urlparse(origin).netloc != request.headers.get("host"):
        return JSONResponse({"detail": "Uploads from other sites are not allowed"}, 403)
    return await call_next(request)


async def read(upload, kinds):
    kind = Path(upload.filename or "").suffix.lower()
    if kind not in kinds:
        raise HTTPException(400, f"{upload.filename}: use one of {', '.join(sorted(kinds))}")
    content = await upload.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, f"{upload.filename} is larger than 100 MB")
    return kind, content


async def read_table(upload):
    kind, content = await read(upload, {".csv", ".xlsx"})
    try:
        table = pd.read_csv(BytesIO(content)) if kind == ".csv" else pd.read_excel(BytesIO(content))
    except Exception as error:
        raise HTTPException(400, f"Could not read {upload.filename}: {error}") from error
    if len(table) < MIN_ROWS:
        raise HTTPException(400, f"{upload.filename} needs at least {MIN_ROWS} rows")
    return table


def load_model(content):
    try:
        model = joblib.load(BytesIO(content))
    except Exception as error:
        raise HTTPException(
            400, f"Could not open the model ({error}). Save it with the same scikit-learn version.") from error
    if not hasattr(model, "predict"):
        raise HTTPException(400, "This file does not contain a scikit-learn model")
    return model


def pick_features(model, table, target, name):
    """Return the columns the model was trained on. Never guess missing ones."""
    X = table.drop(columns=[target], errors="ignore")
    wanted = getattr(model, "feature_names_in_", None)
    if wanted is not None:
        missing = [c for c in wanted if c not in X.columns]
        if missing:
            raise HTTPException(400, f"{name} is missing columns: {', '.join(missing[:10])}")
        return X[list(wanted)]
    count = getattr(model, "n_features_in_", X.shape[1])
    if X.shape[1] != count:
        raise HTTPException(400, f"{name} has {X.shape[1]} feature columns but the model needs {count}")
    return X


def as_input(model, X):
    return X if hasattr(model, "feature_names_in_") else X.to_numpy()


def score(model, X, y, model_type):
    predictions = model.predict(as_input(model, X))
    if model_type == "regression":
        return {"r2": float(r2_score(y, predictions)), "mae": float(mean_absolute_error(y, predictions))}
    metrics = {
        "accuracy": float(accuracy_score(y, predictions)),
        "precision": float(precision_score(y, predictions, average="weighted", zero_division=0)),
        "recall": float(recall_score(y, predictions, average="weighted", zero_division=0)),
        "f1_score": float(f1_score(y, predictions, average="weighted", zero_division=0)),
    }
    if hasattr(model, "predict_proba") and y.nunique() == 2 and len(model.classes_) == 2:
        metrics["roc_auc"] = float(roc_auc_score(y, model.predict_proba(as_input(model, X))[:, 1]))
    return metrics


def run_checks(model, reference, current, target, model_type):
    if target not in reference.columns:
        raise HTTPException(400, f"Old data has no column called '{target}'")
    if reference[target].isna().any():
        raise HTTPException(400, f"Old data has empty values in '{target}'")
    X_old = pick_features(model, reference, target, "Old data")
    X_new = pick_features(model, current, target, "New data")
    has_labels = target in current.columns and current[target].notna().all()
    try:
        before = score(model, X_old, reference[target], model_type)
        after = score(model, X_new, current[target], model_type) if has_labels else None
        X_score, y_score = (X_new, current[target]) if has_labels else (X_old, reference[target])
        sample = X_score.sample(min(500, len(X_score)), random_state=0)
        importance = permutation_importance(
            model, as_input(model, sample), y_score.loc[sample.index], n_repeats=3, random_state=0)
        drift = DriftDetector().detect(X_old, X_new)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(400, f"The model could not score this data: {error}") from error

    main = "r2" if model_type == "regression" else "accuracy"
    drop = before[main] - after[main] if after else None
    advice = []
    if drop is not None and drop > 0.05:
        advice.append(f"{main} fell from {before[main]:.3f} to {after[main]:.3f}. Consider retraining.")
    if drift["overall_drift_detected"]:
        advice.append(f"Changed features: {', '.join(drift['drifted_features'][:5])}. Check where this data comes from.")
    if after is None:
        advice.append("New data has no labels, so only drift was checked.")
    if not advice:
        advice.append("No meaningful change found.")
    share = drift["share_drifted"]
    ranked = sorted(zip(sample.columns, importance.importances_mean), key=lambda p: -p[1])
    return {
        "reference_metrics": before,
        "metrics": after,
        "degraded": bool(drop is not None and drop > 0.05),
        "feature_importance": {str(k): float(v) for k, v in ranked[:10]},
        "drift_analysis": {
            "drift_detected": drift["overall_drift_detected"],
            "severity": "high" if share > 0.5 else "moderate" if share > 0.2 else "low" if share else "none",
            "affected_features": drift["drifted_features"],
            "psi_scores": {k: v["psi"] for k, v in drift["features"].items()},
        },
        "recommendations": advice,
        "rows": {"old": len(X_old), "new": len(X_new)},
    }


def all_results():
    if not STORE.exists():
        return []
    results = [json.loads(p.read_text()) for p in STORE.glob("*.json")]
    return sorted(results, key=lambda r: r["timestamp"], reverse=True)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "frontend" / "dashboard.html")


@app.get("/health")
def health():
    return {"status": "healthy", "datadog_enabled": datadog.enabled}


@app.post("/api/models/check")
async def check_model(
    model_file: UploadFile = File(...),
    reference_file: UploadFile = File(..., description="Old data with the target column"),
    current_file: UploadFile = File(..., description="New data; the target column is optional"),
    target_column: str = Form(...),
    model_name: str = Form("model", max_length=80),
    model_type: str = Form("classification", pattern="^(classification|regression)$"),
):
    _, content = await read(model_file, MODEL_TYPES)
    reference, current = await read_table(reference_file), await read_table(current_file)

    def work():
        return run_checks(load_model(content), reference, current, target_column, model_type)

    result = await run_in_threadpool(work)
    result = {"model_id": uuid.uuid4().hex, "model_name": model_name, "model_type": model_type,
              "timestamp": datetime.now(timezone.utc).isoformat(), **result}
    STORE.mkdir(parents=True, exist_ok=True)
    (STORE / f"{result['model_id']}.json").write_text(json.dumps(result))

    tags = [f"model:{re.sub(r'[^a-z0-9_-]+', '_', model_name.lower())}"]
    psi = result["drift_analysis"]["psi_scores"]
    await run_in_threadpool(datadog.send_metrics, {
        "max_psi": max(psi.values()), "drifted_features": len(result["drift_analysis"]["affected_features"]),
        **(result["metrics"] or {})}, tags)
    if result["degraded"] or result["drift_analysis"]["drift_detected"]:
        await run_in_threadpool(datadog.send_alert, f"{model_name} needs attention",
                                "critical" if result["degraded"] else "warning",
                                " ".join(result["recommendations"]), tags)
    return result


@app.get("/api/models/list")
def list_models():
    results = all_results()
    return {"total_models": len(results), "models": results[:20]}


@app.get("/api/models/{model_id}/results")
def get_results(model_id: str):
    path = STORE / f"{model_id}.json"
    if not re.fullmatch(r"[0-9a-f]{32}", model_id) or not path.exists():
        raise HTTPException(404, "No results for this model")
    return json.loads(path.read_text())


@app.get("/api/metrics/dashboard")
def dashboard_metrics():
    results = all_results()
    scored = [r["metrics"] for r in results if r["metrics"] and "accuracy" in r["metrics"]]
    return {
        "total_tests": len(results),
        "average_accuracy": float(np.mean([m["accuracy"] for m in scored])) if scored else None,
        "average_f1_score": float(np.mean([m["f1_score"] for m in scored])) if scored else None,
        "models_with_drift": sum(r["drift_analysis"]["drift_detected"] for r in results),
        "models_degraded": sum(r["degraded"] for r in results),
    }


if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=8001)
