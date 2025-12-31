import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
import joblib
import numpy as np

# Create dummy training data matching the test data schema
data = {
    'Contract': ['Month-to-month', 'Two year', 'One year', 'Month-to-month'],
    'Dependents': ['No', 'Yes', 'No', 'Yes'],
    'DeviceProtection': ['No', 'Yes', 'No', 'Yes'],
    'InternetService': ['DSL', 'Fiber optic', 'DSL', 'No'],
    'MonthlyCharges': [29.85, 56.95, 53.85, 42.30],
    'tenure': [1, 34, 2, 45],
    'TotalCharges': [29.85, 1889.50, 108.15, 1840.75],
    'Churn': [0, 0, 1, 0]
}
df = pd.DataFrame(data)
X = df.drop('Churn', axis=1)
y = df['Churn']

# Define preprocessing for numeric and categorical features
numeric_features = ['MonthlyCharges', 'tenure', 'TotalCharges']
categorical_features = ['Contract', 'Dependents', 'DeviceProtection', 'InternetService']

numeric_transformer = Pipeline(steps=[
    ('imputer', SimpleImputer(strategy='median')),
    ('scaler', StandardScaler())
])

categorical_transformer = Pipeline(steps=[
    ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
    ('onehot', OneHotEncoder(handle_unknown='ignore'))
])

preprocessor = ColumnTransformer(
    transformers=[
        ('num', numeric_transformer, numeric_features),
        ('cat', categorical_transformer, categorical_features)
    ])

# Append classifier to preprocessing pipeline
clf = Pipeline(steps=[('preprocessor', preprocessor),
                      ('classifier', RandomForestClassifier(n_estimators=10))])

# Train model
clf.fit(X, y)

# Save model
joblib.dump(clf, "d:/ml-model-dashboard/silent-killer/telecom_churn_model.joblib")
print("✅ Created compatible model: telecom_churn_model.joblib")
