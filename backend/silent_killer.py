"""Run all checks and turn them into one status."""

from collections import deque
from datetime import datetime, timezone

import numpy as np

try:
    from .concept_drift_detector import ConceptDriftDetector
    from .datadog_logger import DatadogLogger
    from .drift_detector import DriftDetector
    from .ml_model_trainer import MLModelTrainer
    from .performance_estimator import PerformanceEstimator
except ImportError:  # started as "python backend/app.py"
    from concept_drift_detector import ConceptDriftDetector
    from datadog_logger import DatadogLogger
    from drift_detector import DriftDetector
    from ml_model_trainer import MLModelTrainer
    from performance_estimator import PerformanceEstimator


def now():
    return datetime.now(timezone.utc).isoformat()


def decide(degraded, data_drift, output_drift):
    if degraded and (data_drift or output_drift):
        return "critical", "CRITICAL - Model degradation detected", "Check the input data and retrain"
    if degraded or data_drift or output_drift:
        return "warning", "WARNING - Something changed", "Watch closely and look at the drifted features"
    return "info", "HEALTHY - Model performing normally", "Continue monitoring"


class SilentKiller:
    def __init__(self):
        self.drift = DriftDetector()
        self.trainer = MLModelTrainer()
        self.performance = PerformanceEstimator()
        self.outputs = ConceptDriftDetector()
        self.datadog = DatadogLogger()
        self.alerts = deque(maxlen=100)
        self.analysis_count = 0
        self.ready = False

    def initialize_model(self):
        accuracy, metrics = self.trainer.train_baseline_model()
        labels, probabilities = self.trainer.predict(self.trainer.X_val)
        self.performance.fit(probabilities.max(axis=1), self.trainer.y_val, labels)
        self.outputs.fit_baseline(probabilities)
        self.ready = True
        return accuracy, metrics

    def _finish(self, kind, metrics, degraded):
        level, status, action = decide(
            degraded, metrics["data_drift"]["overall_drift_detected"],
            metrics["concept_drift"]["concept_drift_detected"])
        result = {"timestamp": now(), "analysis_type": kind, "overall_status": status,
                  "recommended_action": action, "alert_severity": level, "metrics": metrics}
        self.analysis_count += 1
        self.datadog.send_metrics({
            "estimated_accuracy": metrics["performance"]["estimated_accuracy"],
            "psi": metrics["data_drift"]["psi"]["score"],
            "unusual_outputs": metrics["concept_drift"]["anomaly_percentage"]})
        if level != "info":
            self.alerts.append(result)
            self.datadog.send_alert("Model degradation", level, status)
        return result

    def _check_batch(self, kind, X, y):
        if not self.ready:
            raise RuntimeError("Model not initialized. Call /api/initialize first")
        labels, probabilities = self.trainer.predict(X)
        performance = self.performance.estimate(probabilities.max(axis=1), y, labels)
        return self._finish(kind, {
            "performance": performance,
            "data_drift": self.drift.detect(self.trainer.X_train, X),
            "concept_drift": self.outputs.detect(probabilities),
        }, performance["degradation_detected"])

    def analyze_healthy_model(self):
        return self._check_batch("HEALTHY MODEL TEST", *self.trainer.clean_batch())

    def analyze_degraded_model(self):
        return self._check_batch("DEGRADED MODEL TEST", *self.trainer.degraded_batch())

    def analyze(self, body):
        """Check numbers sent by any other model."""
        names = ["reference_data", "current_data", "confidence_scores", "predictions", "reference_preds"]
        missing = [n for n in names if n not in body]
        if missing:
            raise ValueError(f"missing fields: {', '.join(missing)}")
        for name in names:
            if not isinstance(body[name], list) or len(body[name]) < 20:
                raise ValueError(f"{name} must be a list with at least 20 values")
        confidence = np.asarray(body["confidence_scores"], float)
        if not (np.isfinite(confidence).all() and (confidence >= 0).all() and (confidence <= 1).all()):
            raise ValueError("confidence_scores must be between 0 and 1")
        baseline = body.get("baseline_accuracy")
        if baseline is not None and not 0 <= float(baseline) <= 1:
            raise ValueError("baseline_accuracy must be between 0 and 1")

        # Average confidence equals accuracy only when the model is calibrated.
        estimated = float(confidence.mean())
        drop = None if baseline is None else float(baseline) - estimated
        outputs = self.drift.detect([str(v) for v in body["reference_preds"]],
                                    [str(v) for v in body["predictions"]])
        degraded = drop is not None and drop > self.performance.max_drop
        return self._finish("CUSTOM", {
            "performance": {"estimated_accuracy": estimated, "actual_accuracy": None,
                            "baseline_accuracy": baseline, "estimated_drop": drop,
                            "average_confidence": estimated, "degradation_detected": degraded},
            "data_drift": self.drift.detect(np.asarray(body["reference_data"], float),
                                            np.asarray(body["current_data"], float)),
            "concept_drift": {"concept_drift_detected": outputs["overall_drift_detected"],
                              "anomaly_percentage": outputs["js_distance"]["score"] * 100},
        }, degraded)

    def get_status(self):
        return {"system": "Silent Killer", "model_trained": self.ready,
                "baseline_accuracy": self.trainer.baseline_accuracy,
                "analysis_count": self.analysis_count, "alerts_count": len(self.alerts),
                "datadog_enabled": self.datadog.enabled}
