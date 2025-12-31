import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import joblib
from datetime import datetime

class MLModelTrainer:
    def __init__(self):
        self.baseline_model = None
        self.baseline_accuracy = None
        self.baseline_metrics = None
        self.training_data = None
        self.training_labels = None
    
    def generate_clean_data(self, n_samples=1000, n_features=20):
        X, y = make_classification(n_samples=n_samples, n_features=n_features, n_informative=15, n_redundant=5, random_state=42, class_sep=1.0)
        return X, y
    
    def generate_degraded_data(self, n_samples=1000, n_features=20):
        X_base, y_base = make_classification(n_samples=n_samples, n_features=n_features, n_informative=15, n_redundant=5, random_state=42, class_sep=1.0)
        noise = np.random.normal(0, 2.0, X_base.shape)
        X_degraded = X_base + noise
        y_degraded = y_base.copy()
        flip_idx = np.random.choice(len(y_degraded), size=int(0.3 * len(y_degraded)), replace=False)
        y_degraded[flip_idx] = 1 - y_degraded[flip_idx]
        return X_degraded, y_degraded
    
    def train_baseline_model(self):
        print("[TRAINING] Generating clean training data...")
        X_train, y_train = self.generate_clean_data(n_samples=2000, n_features=20)
        X_train_split, X_val, y_train_split, y_val = train_test_split(X_train, y_train, test_size=0.2, random_state=42)
        print("[TRAINING] Training Random Forest model...")
        self.baseline_model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        self.baseline_model.fit(X_train_split, y_train_split)
        y_pred = self.baseline_model.predict(X_val)
        accuracy = accuracy_score(y_val, y_pred)
        precision = precision_score(y_val, y_pred, zero_division=0)
        recall = recall_score(y_val, y_pred, zero_division=0)
        f1 = f1_score(y_val, y_pred, zero_division=0)
        self.baseline_accuracy = accuracy
        self.baseline_metrics = {'accuracy': accuracy, 'precision': precision, 'recall': recall, 'f1': f1}
        self.training_data = X_train[:500]
        self.training_labels = y_train[:500]
        print(f"[TRAINING] Baseline model trained!")
        print(f"[METRICS] Accuracy: {accuracy:.4f}, Precision: {precision:.4f}, Recall: {recall:.4f}, F1: {f1:.4f}")
        return accuracy, self.baseline_metrics
    
    def get_predictions_on_data(self, X_data):
        if self.baseline_model is None:
            raise Exception("Model not trained! Call train_baseline_model() first")
        predictions = self.baseline_model.predict(X_data)
        probabilities = self.baseline_model.predict_proba(X_data)
        confidence_scores = np.max(probabilities, axis=1)
        return predictions, confidence_scores
    
    def evaluate_on_new_data(self, X_new, y_new):
        predictions, confidence_scores = self.get_predictions_on_data(X_new)
        accuracy = accuracy_score(y_new, predictions)
        precision = precision_score(y_new, predictions, zero_division=0)
        recall = recall_score(y_new, predictions, zero_division=0)
        f1 = f1_score(y_new, predictions, zero_division=0)
        metrics = {'accuracy': accuracy, 'precision': precision, 'recall': recall, 'f1': f1}
        return metrics, predictions, confidence_scores
