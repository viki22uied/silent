import joblib
import pandas as pd
import numpy as np

try:
    model = joblib.load("d:/ml-model-dashboard/silent-killer/test_model.pkl")
    print(f"Type: {type(model)}")
    if hasattr(model, 'feature_names_in_'):
        print(f"Features: {model.feature_names_in_}")
    elif hasattr(model, 'n_features_in_'):
        print(f"N Features: {model.n_features_in_}")
        
    if hasattr(model, 'steps'):
        print("Pipeline steps:")
        for name, step in model.steps:
            print(f"  - {name}: {type(step)}")

except Exception as e:
    print(f"Error loading model: {e}")
