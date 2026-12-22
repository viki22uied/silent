"""Estimate accuracy without labels, using only the model's confidence.

This is Average Thresholded Confidence (Garg et al., 2022). On labelled
validation data we pick the confidence cut-off where the share of rows above
it equals the accuracy. On new data, the share above that same cut-off is the
estimated accuracy. It cannot see errors the model is confident about.
"""

import numpy as np
from sklearn.metrics import accuracy_score


class PerformanceEstimator:
    def __init__(self, max_drop=0.05):
        self.max_drop = max_drop
        self.cutoff = None
        self.baseline_accuracy = None

    def fit(self, confidence, y_true, predictions):
        confidence = np.asarray(confidence, float)
        self.baseline_accuracy = float(accuracy_score(y_true, predictions))
        self.cutoff = float(np.quantile(confidence, 1 - self.baseline_accuracy))
        return self

    def estimate(self, confidence, y_true=None, predictions=None):
        if self.cutoff is None:
            raise RuntimeError("Call fit() with labelled validation data first")
        confidence = np.asarray(confidence, float)
        estimated = float(np.mean(confidence >= self.cutoff))
        drop = self.baseline_accuracy - estimated
        actual = None
        if y_true is not None and predictions is not None:
            actual = float(accuracy_score(y_true, predictions))
        return {
            "estimated_accuracy": estimated,
            "actual_accuracy": actual,
            "baseline_accuracy": self.baseline_accuracy,
            "estimated_drop": drop,
            "average_confidence": float(confidence.mean()),
            # The alert never uses the labels, because production has none.
            "degradation_detected": bool(drop > self.max_drop),
            "severity": "CRITICAL" if drop > 3 * self.max_drop else "HIGH" if drop > self.max_drop else "NORMAL",
        }
