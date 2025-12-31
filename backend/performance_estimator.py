import numpy as np
from scipy.stats import entropy
from sklearn.metrics import accuracy_score

class PerformanceEstimator:
    """Estimates model performance from confidence scores and ground truth"""
    
    def __init__(self, baseline_confidence=0.92):
        self.baseline = baseline_confidence
    
    def estimate(self, confidence_scores, y_true=None, predictions=None):
        """Model confidence correlates with accuracy"""
        avg_conf = np.mean(confidence_scores)
        var_conf = np.var(confidence_scores)
        
        # Entropy of confidence distribution
        try:
            entropy_conf = entropy(confidence_scores / confidence_scores.sum())
        except:
            entropy_conf = 0
        
        # Calculate actual accuracy if we have ground truth
        actual_accuracy = None
        if y_true is not None and predictions is not None:
            actual_accuracy = accuracy_score(y_true, predictions)
        
        degradation_pct = (self.baseline - avg_conf) / self.baseline * 100
        
        return {
            'estimated_accuracy': float(avg_conf),
            'actual_accuracy': float(actual_accuracy) if actual_accuracy is not None else None,
            'baseline_accuracy': self.baseline,
            'degradation_pct': float(degradation_pct),
            'confidence_variance': float(var_conf),
            'confidence_entropy': float(entropy_conf)
        }
    
    def detect_degradation(self, confidence_scores, y_true=None, predictions=None, threshold=0.75):
        """Detect if model is degrading"""
        metrics = self.estimate(confidence_scores, y_true, predictions)
        
        # Use actual accuracy if available, otherwise use estimated
        avg_conf = metrics['actual_accuracy'] if metrics['actual_accuracy'] is not None else metrics['estimated_accuracy']
        
        is_degraded = avg_conf < threshold
        
        return {
            'degradation_detected': bool(is_degraded),
            'severity': 'CRITICAL' if avg_conf < 0.65 else 'HIGH' if avg_conf < threshold else 'NORMAL',
            'action': 'ALERT - Retrain immediately' if is_degraded else 'Monitor normally',
            **metrics
        }
