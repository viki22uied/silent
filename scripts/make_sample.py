"""Make a sample model and three CSV files to try the dashboard with."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder


def customers(n, seed, shifted=False):
    """Made-up telecom customers. When shifted, the risky ones start to leave less."""
    rng = np.random.default_rng(seed)
    contract = rng.choice(["Monthly", "One year", "Two year"], n, p=[0.55, 0.25, 0.2])
    tenure = rng.integers(1, 72, n)
    charges = rng.normal(95 if shifted else 65, 20, n).clip(20)
    risk = -0.5 + 2.2 * (contract == "Monthly") - 0.06 * tenure + 0.04 * (charges - (95 if shifted else 65))
    churn = rng.random(n) < 1 / (1 + np.exp(-2 * risk))
    return pd.DataFrame({"Contract": contract, "tenure": tenure,
                         "MonthlyCharges": charges.round(2), "Churn": churn.astype(int)})


def main(folder="sample_data"):
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    train = customers(4000, 1)
    model = make_pipeline(
        make_column_transformer((OneHotEncoder(handle_unknown="ignore"), ["Contract"]), remainder="passthrough"),
        RandomForestClassifier(n_estimators=100, min_samples_leaf=10, random_state=0))
    model.fit(train.drop(columns="Churn"), train["Churn"])
    joblib.dump(model, folder / "churn_model.joblib")
    customers(1000, 2).to_csv(folder / "old_data.csv", index=False)
    customers(1000, 3).to_csv(folder / "new_data_healthy.csv", index=False)
    customers(1000, 4, shifted=True).to_csv(folder / "new_data_drifted.csv", index=False)
    print(f"Saved the sample files in {folder.resolve()}")


if __name__ == "__main__":
    main()
