import numpy as np
import pandas as pd
import pytest

from backend.app import app as flask_app
from backend.concept_drift_detector import ConceptDriftDetector
from backend.drift_detector import DriftDetector
from backend.performance_estimator import PerformanceEstimator


@pytest.fixture(scope="module")
def client():
    client = flask_app.test_client()
    assert client.post("/api/test-healthy").status_code == 409
    assert client.post("/api/initialize").json["baseline_accuracy"] > 0.85
    return client


def test_same_data_rarely_alerts():
    rng = np.random.default_rng(0)
    alerts = sum(DriftDetector().detect(rng.normal(size=(1000, 10)), rng.normal(size=(500, 10)))
                 ["overall_drift_detected"] for _ in range(50))
    assert alerts <= 2


def test_only_the_changed_feature_is_named():
    rng = np.random.default_rng(1)
    old = pd.DataFrame(rng.normal(size=(1000, 3)), columns=["a", "b", "c"])
    new = pd.DataFrame(rng.normal(size=(500, 3)), columns=["a", "b", "c"])
    new["b"] += 1
    assert DriftDetector().detect(old, new)["drifted_features"] == ["b"]


def test_values_outside_the_old_range_are_seen():
    result = DriftDetector().detect(np.linspace(0, 1, 500), np.linspace(100, 101, 500))
    assert result["overall_drift_detected"] and np.isfinite(result["psi"]["score"])


def test_new_category_is_drift():
    assert DriftDetector().detect(["x", "y"] * 100, ["z"] * 200)["overall_drift_detected"]


def test_constant_feature_is_fine():
    assert not DriftDetector().detect([1.0] * 100, [1.0] * 100)["overall_drift_detected"]
    assert DriftDetector().detect([1.0] * 100, [2.0] * 100)["overall_drift_detected"]


def test_accuracy_estimate_matches_the_baseline():
    rng = np.random.default_rng(2)
    confidence = rng.uniform(0.5, 1, 5000)
    right = rng.random(5000) < confidence
    estimator = PerformanceEstimator().fit(confidence, np.ones(5000), right.astype(int))
    assert estimator.estimate(confidence)["estimated_accuracy"] == pytest.approx(right.mean(), abs=0.01)
    assert estimator.estimate(np.full(100, 0.51))["severity"] == "CRITICAL"


def test_unusual_outputs_raise_the_share():
    rng = np.random.default_rng(3)
    detector = ConceptDriftDetector().fit_baseline(rng.normal(0.9, 0.02, 1000))
    assert not detector.detect(rng.normal(0.9, 0.02, 1000))["concept_drift_detected"]
    assert detector.detect(rng.normal(0.5, 0.02, 1000))["concept_drift_detected"]


def test_healthy_and_degraded_batches(client):
    healthy = client.post("/api/test-healthy").json
    assert healthy["alert_severity"] == "info"
    degraded = client.post("/api/test-degraded").json
    assert degraded["alert_severity"] == "critical"
    performance = degraded["metrics"]["performance"]
    assert performance["actual_accuracy"] < performance["baseline_accuracy"] - 0.05
    assert client.get("/api/alerts").json["critical_alerts"] >= 1


def test_analyze(client):
    rng = np.random.default_rng(4)
    body = {
        "reference_data": rng.normal(size=500).tolist(), "current_data": rng.normal(size=500).tolist(),
        "confidence_scores": [0.9] * 500, "predictions": [0, 1] * 250, "reference_preds": [0, 1] * 250,
        "baseline_accuracy": 0.9,
    }
    assert client.post("/api/analyze", json=body).json["alert_severity"] == "info"
    body["current_data"] = (rng.normal(size=500) + 2).tolist()
    body["confidence_scores"] = [0.6] * 500
    assert client.post("/api/analyze", json=body).json["alert_severity"] == "critical"


@pytest.mark.parametrize("body", [None, {}, {"reference_data": [1]}])
def test_analyze_rejects_bad_input(client, body):
    assert client.post("/api/analyze", json=body).status_code == 400


def test_page_opens(client):
    assert b"Silent Killer" in client.get("/").data
