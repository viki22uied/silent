"""Train the demo model and make clean or noisy test data for it."""

import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split


class MLModelTrainer:
    def __init__(self, seed=42):
        self.rng = np.random.default_rng(seed)
        # One pool, split once, so every part comes from the same problem and
        # no row is used for both training and testing.
        X, y = make_classification(
            n_samples=8000, n_features=20, n_informative=15, n_redundant=5,
            class_sep=1.5, random_state=seed,
        )
        self.X_train, rest_X, self.y_train, rest_y = train_test_split(
            X, y, train_size=4000, random_state=seed, stratify=y)
        self.X_val, self.X_live, self.y_val, self.y_live = train_test_split(
            rest_X, rest_y, train_size=2000, random_state=seed, stratify=rest_y)
        self.baseline_model = None
        self.baseline_accuracy = None
        self.baseline_metrics = None

    def train_baseline_model(self):
        self.baseline_model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
        self.baseline_model.fit(self.X_train, self.y_train)
        predictions = self.baseline_model.predict(self.X_val)
        self.baseline_accuracy = float(accuracy_score(self.y_val, predictions))
        self.baseline_metrics = {
            "accuracy": self.baseline_accuracy,
            "precision": float(precision_score(self.y_val, predictions)),
            "recall": float(recall_score(self.y_val, predictions)),
            "f1": float(f1_score(self.y_val, predictions)),
        }
        return self.baseline_accuracy, self.baseline_metrics

    def clean_batch(self, n=500):
        rows = self.rng.choice(len(self.X_live), n, replace=False)
        return self.X_live[rows].copy(), self.y_live[rows]

    def degraded_batch(self, n=500, noise=3.0):
        """The same kind of rows, with noise added to the inputs."""
        X, y = self.clean_batch(n)
        return X + self.rng.normal(0, noise, X.shape), y

    def predict(self, X):
        if self.baseline_model is None:
            raise RuntimeError("Train the model first")
        probabilities = self.baseline_model.predict_proba(X)
        labels = self.baseline_model.classes_[probabilities.argmax(axis=1)]
        return labels, probabilities
