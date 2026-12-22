"""Detect a change in what the model outputs.

An Isolation Forest learns the usual output probabilities. About 5% of normal
rows look unusual by design, so we alert only when the share is well above that.
"""

import numpy as np
from sklearn.ensemble import IsolationForest


class ConceptDriftDetector:
    def __init__(self, expected=0.05, alert_at=0.10):
        self.alert_at = alert_at
        self.model = IsolationForest(contamination=expected, random_state=42)
        self.fitted = False

    @staticmethod
    def _table(outputs):
        outputs = np.asarray(outputs, float)
        return outputs.reshape(-1, 1) if outputs.ndim == 1 else outputs

    def fit_baseline(self, outputs):
        self.model.fit(self._table(outputs))
        self.fitted = True
        return self

    def detect(self, outputs):
        if not self.fitted:
            raise RuntimeError("Call fit_baseline() first")
        share = float(np.mean(self.model.predict(self._table(outputs)) == -1))
        return {
            "concept_drift_detected": bool(share > self.alert_at),
            "anomaly_percentage": share * 100,
            "severity": "HIGH" if share > 2 * self.alert_at else "MEDIUM" if share > self.alert_at else "LOW",
        }
