from drift_detector import DriftDetector
from performance_estimator import PerformanceEstimator
from concept_drift_detector import ConceptDriftDetector
from ml_model_trainer import MLModelTrainer
import numpy as np
from datetime import datetime

class SilentKiller:
    def __init__(self):
        self.drift_detector = DriftDetector()
        self.perf_estimator = PerformanceEstimator()
        self.concept_detector = ConceptDriftDetector()
        self.ml_trainer = MLModelTrainer()
        self.alerts = []
        self.analysis_count = 0
        print("[SYSTEM] SilentKiller initialized")
    
    def initialize_model(self):
        print("[SYSTEM] Training baseline model...")
        accuracy, metrics = self.ml_trainer.train_baseline_model()
        print(f"[SYSTEM] Baseline model ready: {accuracy*100:.2f}% accuracy")
        return accuracy
    
    def analyze_healthy_model(self):
        print("\n[ANALYSIS] Analyzing HEALTHY model...")
        X_clean, y_clean = self.ml_trainer.generate_clean_data(n_samples=500)
        predictions, confidence_scores = self.ml_trainer.get_predictions_on_data(X_clean)
        X_reference = self.ml_trainer.training_data
        data_drift = self.drift_detector.detect(X_reference.flatten(), X_clean.flatten())
        perf = self.perf_estimator.detect_degradation(confidence_scores, y_clean, predictions)
        if not self.concept_detector.fitted:
            self.concept_detector.fit_baseline(predictions)
        concept = self.concept_detector.detect(predictions)
        has_data_drift = data_drift['overall_drift_detected']
        has_perf_degradation = perf['degradation_detected']
        has_concept_drift = concept['concept_drift_detected']
        if has_perf_degradation and (has_data_drift or has_concept_drift):
            status = 'CRITICAL - Model degradation detected'
            action = 'IMMEDIATE RETRAINING REQUIRED'
            alert_severity = 'critical'
        elif has_perf_degradation or has_concept_drift:
            status = 'WARNING - Potential degradation'
            action = 'Monitor closely, plan retraining'
            alert_severity = 'warning'
        else:
            status = 'HEALTHY - Model performing normally'
            action = 'Continue monitoring'
            alert_severity = 'info'
        results = {'timestamp': datetime.utcnow().isoformat(), 'analysis_type': 'HEALTHY MODEL TEST', 'overall_status': status, 'recommended_action': action, 'alert_severity': alert_severity, 'metrics': {'data_drift': data_drift, 'performance': perf, 'concept_drift': concept}}
        self.analysis_count += 1
        if alert_severity in ['critical', 'warning']:
            self.alerts.append(results)
        return results
    
    def analyze_degraded_model(self):
        print("\n[ANALYSIS] Analyzing DEGRADED model...")
        X_degraded, y_degraded = self.ml_trainer.generate_degraded_data(n_samples=500)
        predictions, confidence_scores = self.ml_trainer.get_predictions_on_data(X_degraded)
        X_reference = self.ml_trainer.training_data
        data_drift = self.drift_detector.detect(X_reference.flatten(), X_degraded.flatten())
        perf = self.perf_estimator.detect_degradation(confidence_scores, y_degraded, predictions)
        concept = self.concept_detector.detect(predictions)
        has_data_drift = data_drift['overall_drift_detected']
        has_perf_degradation = perf['degradation_detected']
        has_concept_drift = concept['concept_drift_detected']
        if has_perf_degradation and (has_data_drift or has_concept_drift):
            status = 'CRITICAL - Model degradation detected'
            action = 'IMMEDIATE RETRAINING REQUIRED'
            alert_severity = 'critical'
        elif has_perf_degradation or has_concept_drift:
            status = 'WARNING - Potential degradation'
            action = 'Monitor closely, plan retraining'
            alert_severity = 'warning'
        else:
            status = 'HEALTHY - Model performing normally'
            action = 'Continue monitoring'
            alert_severity = 'info'
        results = {'timestamp': datetime.utcnow().isoformat(), 'analysis_type': 'DEGRADED MODEL TEST', 'overall_status': status, 'recommended_action': action, 'alert_severity': alert_severity, 'metrics': {'data_drift': data_drift, 'performance': perf, 'concept_drift': concept}}
        self.analysis_count += 1
        if alert_severity in ['critical', 'warning']:
            self.alerts.append(results)
        return results
    
    def get_status(self):
        return {'system': 'SilentKiller ML Degradation Detection', 'model_trained': self.ml_trainer.baseline_model is not None, 'baseline_accuracy': self.ml_trainer.baseline_accuracy, 'analyses_completed': self.analysis_count, 'alerts_triggered': len(self.alerts), 'timestamp': datetime.utcnow().isoformat()}
