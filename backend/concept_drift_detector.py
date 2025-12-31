import numpy as np
from sklearn.ensemble import IsolationForest

class ConceptDriftDetector:
    """Detects concept drift (output distribution shift)"""
    
    def __init__(self):
        self.if_model = IsolationForest(contamination=0.05, random_state=42)
        self.fitted = False
    
    def fit_baseline(self, baseline_predictions):
        """Learn baseline prediction distribution"""
        self.if_model.fit(baseline_predictions.reshape(-1, 1))
        self.fitted = True
    
    def detect(self, current_predictions):
        """Detect if predictions have drifted"""
        if not self.fitted:
            # Auto-fit on first call
            self.fit_baseline(current_predictions)
            return {'concept_drift_detected': False, 'anomaly_percentage': 0}
        
        anomaly_scores = self.if_model.decision_function(
            current_predictions.reshape(-1, 1)
        )
        anomaly_pct = (anomaly_scores > 0).sum() / len(anomaly_scores) * 100
        
        return {
            'concept_drift_detected': bool(anomaly_pct > 5),
            'anomaly_percentage': float(anomaly_pct),
            'mean_anomaly_score': float(anomaly_scores.mean()),
            'severity': 'HIGH' if anomaly_pct > 10 else 'MEDIUM' if anomaly_pct > 5 else 'LOW'
        }
