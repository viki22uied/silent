"""Demo API and page: train a model, then check clean and noisy data."""

import logging
import os
import sys
import threading
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silent_killer import SilentKiller, now  # noqa: E402

load_dotenv()
logging.basicConfig(level=logging.INFO)
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
killer = SilentKiller()
lock = threading.Lock()


@app.errorhandler(ValueError)
@app.errorhandler(TypeError)
def bad_input(error):
    return jsonify({"error": str(error)}), 400


@app.errorhandler(RuntimeError)
def not_ready(error):
    return jsonify({"error": str(error)}), 409


@app.get("/")
def home():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "healthy", "timestamp": now(), "model_initialized": killer.ready})


@app.post("/api/initialize")
def initialize():
    with lock:
        accuracy, metrics = killer.initialize_model()
    return jsonify({"success": True, "baseline_accuracy": accuracy,
                    "baseline_metrics": metrics, "timestamp": now()})


@app.post("/api/test-healthy")
def test_healthy():
    with lock:
        return jsonify(killer.analyze_healthy_model())


@app.post("/api/test-degraded")
def test_degraded():
    with lock:
        return jsonify(killer.analyze_degraded_model())


@app.post("/api/analyze")
def analyze():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValueError("send a JSON object")
    with lock:
        return jsonify(killer.analyze(body))


@app.get("/api/status")
def status():
    return jsonify(killer.get_status())


@app.get("/api/alerts")
def alerts():
    items = list(killer.alerts)
    levels = [a["alert_severity"] for a in items]
    return jsonify({"total_alerts": len(items), "alerts": items,
                    "critical_alerts": levels.count("critical"), "warning_alerts": levels.count("warning")})


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=5003)
