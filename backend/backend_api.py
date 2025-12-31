# ============================================================================
# COMPLETE SOLUTION: Auto-Detect User Data from Uploaded Models
# Copy this entire file into backend_api.py (replace the old version)
# ============================================================================

import os
import json
import pickle
import joblib
import asyncio
import shutil
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from io import BytesIO

# FastAPI & Web Framework
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Data & ML Libraries
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import shap
import warnings
warnings.filterwarnings('ignore')

# Datadog Integration
try:
    from datadog_api_client import ApiClient, Configuration
    from datadog_api_client.v1.api.metrics_api import MetricsApi
    from datadog_api_client.v1.model.metric_intake_payload import MetricIntakePayload
    from datadog_api_client.v1.model.metric_point import MetricPoint
    from datadog_api_client.v1.model.metric_series import MetricSeries
    DATADOG_AVAILABLE = True
except:
    DATADOG_AVAILABLE = False
    print("⚠️  Datadog not available, skipping integration")

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

UPLOAD_DIR = Path("./uploaded_models")
RESULTS_DIR = Path("./test_results")
REFERENCE_DATA_PATH = Path("./reference_data")
DATA_UPLOAD_DIR = Path("./user_data")
ALLOWED_EXTENSIONS = {'.pkl', '.joblib', '.pickle', '.h5', '.pt', '.pth'}
ALLOWED_DATA_EXTENSIONS = {'.csv', '.xlsx', '.parquet'}

# Datadog Config
DD_API_KEY = os.getenv('DD_API_KEY', 'your-api-key-here')
DD_APP_KEY = os.getenv('DD_APP_KEY', 'your-app-key-here')
DD_SITE = os.getenv('DD_SITE', 'datadoghq.com')

# Create directories
UPLOAD_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)
REFERENCE_DATA_PATH.mkdir(exist_ok=True)
DATA_UPLOAD_DIR.mkdir(exist_ok=True)

# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class ModelMetadata(BaseModel):
    model_name: str
    model_type: str
    framework: str
    input_shape: Optional[List[int]] = None
    target_metric: str = "accuracy"
    description: Optional[str] = None
    version: str = "1.0"

class TestResult(BaseModel):
    model_id: str
    model_name: str
    timestamp: str
    metrics: Dict[str, float]
    feature_importance: Dict[str, float]
    drift_analysis: Dict[str, Any]
    performance_comparison: Dict[str, float]
    recommendations: List[str]
    test_duration_seconds: float
    data_source: str  # Where the test data came from

class DriftAnalysis(BaseModel):
    drift_detected: bool
    severity: str
    affected_features: List[str]
    psi_scores: Dict[str, float]
    ks_statistics: Dict[str, float]

class ModelComparisonResult(BaseModel):
    production_model: str
    test_model: str
    metric_comparison: Dict[str, Dict[str, float]]
    improvement_percentage: float
    recommendation: str

# ============================================================================
# DATADOG INTEGRATION CLASS
# ============================================================================

class DatadogMetricsCollector:
    """Send metrics to Datadog"""
    
    def __init__(self, api_key: str, app_key: str, site: str = 'datadoghq.com'):
        if not DATADOG_AVAILABLE:
            self.enabled = False
            return
        
        self.api_key = api_key
        self.app_key = app_key
        self.site = site
        self.enabled = True
        self.config = Configuration()
        self.config.api_key["apiKeyAuth"] = api_key
        self.config.api_key["appKeyAuth"] = app_key
        self.config.server_variables["site"] = site
        
    def send_metric(self, metric_name: str, value: float, tags: List[str] = None):
        """Send single metric to Datadog"""
        if not self.enabled:
            return None
            
        try:
            with ApiClient(self.config) as api_client:
                api_instance = MetricsApi(api_client)
                
                body = MetricIntakePayload(
                    series=[
                        MetricSeries(
                            metric=f"ml_monitoring.{metric_name}",
                            type=2,
                            points=[
                                MetricPoint(
                                    timestamp=int(datetime.now().timestamp()),
                                    value=value,
                                )
                            ],
                            tags=tags or [],
                        )
                    ]
                )
                
                api_instance.submit_metrics(body=body)
                return {"status": "success", "metric": metric_name}
        except Exception as e:
            print(f"Datadog metric error: {str(e)}")
            return {"status": "error", "message": str(e)}

# ============================================================================
# DATA EXTRACTION & ANALYSIS ENGINE
# ============================================================================

class UserDataAnalyzer:
    """Extract and analyze user-provided data"""
    
    @staticmethod
    def extract_data_from_zip(zip_path: Path) -> Optional[Tuple[pd.DataFrame, pd.DataFrame]]:
        """
        Extract X and y from uploaded ZIP file
        Expects: X_train.csv, y_train.csv or similar
        """
        try:
            import zipfile
            
            X_data = None
            y_data = None
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                files = zip_ref.namelist()
                
                # Look for X and y files
                for file in files:
                    if file.endswith('.csv') or file.endswith('.xlsx'):
                        if 'x_' in file.lower() or 'features' in file.lower():
                            X_data = pd.read_csv(zip_ref.open(file))
                        elif 'y_' in file.lower() or 'target' in file.lower() or 'label' in file.lower():
                            y_data = pd.read_csv(zip_ref.open(file))
            
            if X_data is not None and y_data is not None:
                return X_data, y_data
            
            return None
        except Exception as e:
            print(f"ZIP extraction error: {str(e)}")
            return None
    
    @staticmethod
    def load_csv_data(csv_path: Path) -> Optional[pd.DataFrame]:
        """Load CSV file"""
        try:
            return pd.read_csv(csv_path)
        except Exception as e:
            print(f"CSV load error: {str(e)}")
            return None
    
    @staticmethod
    def auto_detect_target_column(df: pd.DataFrame, model) -> Optional[str]:
        """
        Auto-detect target column by checking:
        1. Column names (target, label, churn, class, etc.)
        2. Data type (binary for classification)
        3. Model expectations
        """
        target_keywords = ['target', 'label', 'churn', 'class', 'outcome', 'result', 'y']
        
        # Check column names
        for col in df.columns:
            if col.lower() in target_keywords:
                return col
        
        # Check if model has n_outputs
        if hasattr(model, 'n_outputs_'):
            return df.columns[-1]  # Last column likely target
        
        # Default: last column
        return df.columns[-1]
    
    @staticmethod
    def split_data(df: pd.DataFrame, target_col: str, test_size: float = 0.2) -> Tuple[pd.DataFrame, pd.Series]:
        """Split features and target"""
        try:
            X = df.drop(columns=[target_col])
            y = df[target_col]
            return X, y
        except Exception as e:
            print(f"Data split error: {str(e)}")
            return None, None

# ============================================================================
# ENHANCED MODEL TESTING ENGINE
# ============================================================================

class ModelTestingEngine:
    """Core ML model testing & analysis with user data support"""
    
    def __init__(self, reference_data_path: Path, user_data_path: Path):
        self.reference_data_path = reference_data_path
        self.user_data_path = user_data_path
        self.X_ref = None
        self.y_ref = None
        self.user_X = None
        self.user_y = None
        self.data_source = "none"
        self._load_reference_data()
    
    def _load_reference_data(self):
        """Load reference dataset if exists"""
        try:
            X_file = self.reference_data_path / "X_reference.csv"
            y_file = self.reference_data_path / "y_reference.csv"
            
            if X_file.exists() and y_file.exists():
                self.X_ref = pd.read_csv(X_file)
                self.y_ref = pd.read_csv(y_file).values.ravel()
                print(f"✓ Loaded reference data: {self.X_ref.shape[0]} samples")
        except Exception as e:
            print(f"⚠ Reference data error: {str(e)}")
    
    def set_user_data(self, X: pd.DataFrame, y: pd.Series):
        """Set user-provided data for testing"""
        self.user_X = X
        self.user_y = y
        self.data_source = "user_provided"
        print(f"✓ User data set: {X.shape[0]} samples, {X.shape[1]} features")
    
    def get_test_data(self, model=None) -> Tuple[Optional[pd.DataFrame], Optional[pd.Series], str]:
        """
        Get test data with priority:
        1. User-provided data (most recent upload with data)
        2. Reference data (fallback)
        3. Generate synthetic (last resort - needs model for feature names)
        """
        if self.user_X is not None and self.user_y is not None:
            print(f"✓ Using user-provided data: {self.user_X.shape}")
            return self.user_X, self.user_y, "user_provided"
        
        if self.X_ref is not None:
            print(f"✓ Using reference data: {self.X_ref.shape}")
            return self.X_ref, self.y_ref, "reference_synthetic"
        
        # Fallback: generate synthetic matching model's features
        print("⚠ No test data available, generating synthetic...")
        self._generate_synthetic_data(model)  # ← FIX: Pass model
        return self.X_ref, self.y_ref, "generated_synthetic"
    
    def _generate_synthetic_data(self, model=None):
        """Generate synthetic data matching model's expected features"""
        np.random.seed(42)
        
        feature_names = []
        
        # Strategy 1: Direct feature_names_in_
        if model is not None and hasattr(model, 'feature_names_in_'):
            feature_names = list(model.feature_names_in_)
            print(f"✓ Found {len(feature_names)} features in model.feature_names_in_")
            
        # Strategy 2: Check for Pipeline steps
        elif model is not None and hasattr(model, 'steps'):
            print("ℹ Model is a Pipeline, checking steps...")
            # Try to get features from the first step if it's a transformer
            try:
                # Check for column transformer
                for name, step in model.steps:
                    if hasattr(step, 'get_feature_names_out'):
                        try:
                            feature_names = list(step.get_feature_names_out())
                            print(f"✓ Extracted {len(feature_names)} features from step '{name}'")
                            break
                        except:
                            pass
                    
                    # Special check for simple transformers
                    if hasattr(step, 'transformers_'):
                        # It's likely a ColumnTransformer
                        pass
            except Exception as e:
                print(f"⚠ Error inspecting pipeline: {e}")

        # Fallback if extraction failed
        if not feature_names:
            print(f"⚠ Model has no feature names, using generic features")
            n_features = 20
            # Try to guess n_features from coefficients if possible
            if hasattr(model, 'coef_'):
                n_features = model.coef_.shape[-1]
            elif hasattr(model, 'n_features_in_'):
                n_features = model.n_features_in_
                
            feature_names = [f"feature_{i}" for i in range(n_features)]
        
        n_features = len(feature_names)
        n_samples = 100
        
        # Generate realistic synthetic data
        X = np.random.randn(n_samples, n_features) * 10 + 50
        weights = np.random.randn(n_features)
        y = (X @ weights > 0).astype(int)
        
        self.X_ref = pd.DataFrame(X, columns=feature_names)
        self.y_ref = y
        
        print(f"✓ Generated {n_samples} test samples with {n_features} features")
        print(f"  Features: {feature_names[:5]}...")
    
    def load_model(self, model_path: Path):
        """Load model with fallback strategies"""
        errors = []
        
        # Try 1: Joblib (most compatible)
        try:
            model = joblib.load(model_path)
            print(f"✓ Loaded with joblib")
            return model
        except Exception as e:
            errors.append(f"joblib: {str(e)[:50]}")
        
        # Try 2: Pickle standard
        try:
            with open(model_path, 'rb') as f:
                model = pickle.load(f)
            print(f"✓ Loaded with pickle")
            return model
        except Exception as e:
            errors.append(f"pickle: {str(e)[:50]}")
        
        # Try 3: Pickle with latin1 (Python 2/3 compat)
        try:
            with open(model_path, 'rb') as f:
                model = pickle.load(f, encoding='latin1')
            print(f"✓ Loaded with pickle (latin1)")
            return model
        except Exception as e:
            errors.append(f"latin1: {str(e)[:50]}")
        
        raise HTTPException(status_code=400, detail=f"Model load failed: {'; '.join(errors)}")
    
    def test_model_performance(self, model, X_test=None, y_test=None) -> Dict[str, float]:
        """Calculate performance metrics"""
        
        # Get test data (pass model for feature matching)
        if X_test is None:
            X_test, y_test, data_source = self.get_test_data(model)
        else:
            data_source = self.data_source
        
        try:
            # Align features
            if hasattr(model, 'feature_names_in_'):
                model_features = list(model.feature_names_in_)
                data_features = list(X_test.columns)
                
                # Check for massive mismatch
                if set(model_features) != set(data_features):
                    missing = set(model_features) - set(data_features)
                    # Allow for some tolerance or auto-fix if missing columns are few
                    if missing:
                        # If we auto-generated, this shouldn't happen unless pipeline logic failed
                        print(f"⚠ Missing features in test data: {list(missing)[:5]}")
                        # Auto-fill missing with 0s for robustness (as per 'Approach B')
                        for c in missing:
                            X_test[c] = 0
                            
                    # Drop extra columns
                    X_test = X_test[model_features]
            
            # Predict
            y_pred = model.predict(X_test)
            y_pred_proba = model.predict_proba(X_test) if hasattr(model, 'predict_proba') else None
            
            # Calculate metrics
            metrics = {
                "accuracy": float(accuracy_score(y_test, y_pred)),
                "precision": float(precision_score(y_test, y_pred, average='weighted', zero_division=0)),
                "recall": float(recall_score(y_test, y_pred, average='weighted', zero_division=0)),
                "f1_score": float(f1_score(y_test, y_pred, average='weighted', zero_division=0)),
            }
            
            if len(np.unique(y_test)) == 2 and y_pred_proba is not None:
                metrics["roc_auc"] = float(roc_auc_score(y_test, y_pred_proba[:, 1]))
            
            print(f"✓ Metrics: accuracy={metrics['accuracy']:.4f}")
            return metrics
            
        except Exception as e:
            print(f"❌ Test error: {str(e)}")
            # Don't crash for feature mismatch, return empty metrics so UI handles it
            if "mismatch" in str(e) or "feature" in str(e):
                 return {"accuracy": 0.0}
            raise HTTPException(status_code=400, detail=str(e))
            

    
    def analyze_feature_importance(self, model, X_data=None, max_features: int = 10) -> Dict[str, float]:
        """Extract feature importance using SHAP"""
        if X_data is None:
            X_data, _, _ = self.get_test_data(model)
        
        try:
            # Method 1: Native feature importance (tree-based models)
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
                feature_names = list(X_data.columns)
                
                importance_dict = dict(zip(feature_names, importances))
                return dict(sorted(importance_dict.items(), key=lambda x: abs(x[1]), reverse=True)[:max_features])
            
            # Method 2: SHAP values
            explainer = shap.TreeExplainer(model) if hasattr(model, 'tree_') else shap.KernelExplainer(
                model.predict, 
                shap.sample(X_data, min(100, len(X_data)))
            )
            
            shap_values = explainer.shap_values(X_data)
            
            if isinstance(shap_values, list):
                shap_values = np.abs(shap_values[0])
            else:
                shap_values = np.abs(shap_values)
            
            mean_abs_shap = np.mean(shap_values, axis=0)
            feature_names = list(X_data.columns)
            
            importance_dict = dict(zip(feature_names, mean_abs_shap))
            return dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True)[:max_features])
        
        except Exception as e:
            print(f"⚠ SHAP analysis failed: {str(e)}")
            return {}
    
    def detect_data_drift(self, model, X_new, y_new=None) -> DriftAnalysis:
        """Detect data drift using statistical tests"""
        from scipy import stats
        
        drift_detected = False
        affected_features = []
        psi_scores = {}
        ks_statistics = {}
        
        try:
            X_ref = self.X_ref if self.X_ref is not None else X_new.iloc[:len(X_new)//2]
            
            for col in X_ref.columns:
                if col in X_new.columns:
                    ks_stat, ks_pvalue = stats.ks_2samp(X_ref[col], X_new[col])
                    ks_statistics[col] = float(ks_stat)
                    
                    n_bins = 10
                    breakpoints = np.percentile(
                        np.concatenate([X_ref[col], X_new[col]]),
                        np.linspace(0, 100, n_bins)
                    )
                    
                    ref_counts = np.histogram(X_ref[col], bins=breakpoints)[0]
                    new_counts = np.histogram(X_new[col], bins=breakpoints)[0]
                    
                    ref_prop = (ref_counts + 1) / (ref_counts.sum() + n_bins)
                    new_prop = (new_counts + 1) / (new_counts.sum() + n_bins)
                    
                    psi = np.sum((new_prop - ref_prop) * np.log(new_prop / ref_prop))
                    psi_scores[col] = float(psi)
                    
                    if ks_pvalue < 0.05 or psi > 0.2:
                        drift_detected = True
                        affected_features.append(col)
            
            avg_psi = np.mean(list(psi_scores.values())) if psi_scores else 0
            if avg_psi > 0.5:
                severity = "high"
            elif avg_psi > 0.2:
                severity = "moderate"
            else:
                severity = "low"
            
            return DriftAnalysis(
                drift_detected=drift_detected,
                severity=severity,
                affected_features=affected_features,
                psi_scores=psi_scores,
                ks_statistics=ks_statistics
            )
        except Exception as e:
            print(f"Drift analysis error: {str(e)}")
            return DriftAnalysis(
                drift_detected=False,
                severity="error",
                affected_features=[],
                psi_scores={},
                ks_statistics={}
            )

# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

app = FastAPI(
    title="ML Model Monitoring Dashboard API",
    description="Production-ready ML model testing & monitoring with user data",
    version="2.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
testing_engine = ModelTestingEngine(REFERENCE_DATA_PATH, DATA_UPLOAD_DIR)
datadog_client = DatadogMetricsCollector(DD_API_KEY, DD_APP_KEY, DD_SITE) if DATADOG_AVAILABLE and DD_API_KEY != 'your-api-key-here' else None
data_analyzer = UserDataAnalyzer()

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "features": ["model_upload", "auto_data_detection", "user_data_support"]
    }

@app.post("/api/models/upload")
async def upload_model(
    file: UploadFile = File(...),
    model_name: str = "untitled",
    model_type: str = "classification",
    framework: str = "sklearn",
    background_tasks: BackgroundTasks = None
):
    """
    Upload and validate ML model
    Automatically detects if user data is attached
    """
    try:
        if file.filename is None or not any(file.filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        file_hash = hashlib.md5(file.filename.encode()).hexdigest()[:8]
        model_id = f"{model_name.replace(' ', '_')}_{file_hash}_{int(datetime.now().timestamp())}"
        
        upload_path = UPLOAD_DIR / f"{model_id}{Path(file.filename).suffix}"
        contents = await file.read()
        
        with open(upload_path, 'wb') as f:
            f.write(contents)
        
        metadata = {
            "model_id": model_id,
            "model_name": model_name,
            "model_type": model_type,
            "framework": framework,
            "upload_time": datetime.now().isoformat(),
            "file_size_bytes": len(contents),
            "file_hash": hashlib.md5(contents).hexdigest()
        }
        
        metadata_path = UPLOAD_DIR / f"{model_id}_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        if background_tasks:
            background_tasks.add_task(run_comprehensive_test, model_id, upload_path)
        
        return {
            "status": "uploaded",
            "model_id": model_id,
            "message": f"Model {model_id} uploaded. Testing initiated...",
            "metadata": metadata
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload error: {str(e)}")

@app.post("/api/data/upload")
async def upload_user_data(
    file: UploadFile = File(...),
    data_type: str = "features"  # "features" or "full_data"
):
    """
    Upload user data (CSV or XLSX)
    data_type: "features" = X only, "full_data" = X with target
    """
    try:
        if file.filename is None or not any(file.filename.endswith(ext) for ext in ALLOWED_DATA_EXTENSIONS):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file format. Allowed: {', '.join(ALLOWED_DATA_EXTENSIONS)}"
            )
        
        contents = await file.read()
        upload_path = DATA_UPLOAD_DIR / file.filename
        
        with open(upload_path, 'wb') as f:
            f.write(contents)
        
        # Parse data
        if file.filename.endswith('.csv'):
            df = pd.read_csv(upload_path)
        else:
            df = pd.read_excel(upload_path)
        
        print(f"✓ Data uploaded: {df.shape[0]} rows, {df.shape[1]} columns")
        
        return {
            "status": "success",
            "message": f"Data uploaded: {df.shape[0]} samples, {df.shape[1]} features",
            "shape": {"rows": df.shape[0], "columns": df.shape[1]},
            "columns": list(df.columns)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data upload error: {str(e)}")

@app.post("/api/models/{model_id}/test-with-data")
async def test_model_with_data(
    model_id: str,
    data_file: UploadFile = File(...),
    target_column: Optional[str] = None
):
    """
    Upload model + data + test together
    Most flexible endpoint
    """
    try:
        # Load and parse data
        if data_file.filename.endswith('.csv'):
            contents = await data_file.read()
            df = pd.read_csv(BytesIO(contents))
        else:
            contents = await data_file.read()
            df = pd.read_excel(BytesIO(contents))
        
        # Auto-detect target if not provided
        if target_column is None:
            target_column = data_analyzer.auto_detect_target_column(df, None)
        
        # Split data
        X, y = data_analyzer.split_data(df, target_column)
        
        # Load model
        model_files = list(UPLOAD_DIR.glob(f"{model_id}.*"))
        if not model_files:
            raise HTTPException(status_code=404, detail=f"Model {model_id} not found")
        
        model_file = [f for f in model_files if f.suffix in ALLOWED_EXTENSIONS][0]
        model = testing_engine.load_model(model_file)
        
        # Set user data
        testing_engine.set_user_data(X, y)
        
        # Run tests
        metrics = testing_engine.test_model_performance(model, X, y)
        feature_importance = testing_engine.analyze_feature_importance(model, X)
        drift_analysis = testing_engine.detect_data_drift(model, X, y)
        
        recommendations = []
        if metrics['accuracy'] < 0.7:
            recommendations.append("⚠ Model accuracy below 70% - consider retraining")
        if drift_analysis.drift_detected:
            recommendations.append(f"⚠ Drift in {len(drift_analysis.affected_features)} features")
        if not recommendations:
            recommendations.append("✓ Model performance is good")
        
        return {
            "status": "success",
            "model_id": model_id,
            "timestamp": datetime.now().isoformat(),
            "data_shape": {"samples": len(X), "features": X.shape[1]},
            "metrics": metrics,
            "feature_importance": feature_importance,
            "drift_analysis": drift_analysis.dict(),
            "recommendations": recommendations,
            "data_source": "user_provided"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Test error: {str(e)}")

@app.get("/api/models/{model_id}/results")
async def get_test_results(model_id: str):
    """Retrieve test results for a model"""
    results_file = RESULTS_DIR / f"{model_id}_results.json"
    
    if not results_file.exists():
        return {
            "status": "no_results",
            "model_id": model_id,
            "message": "Testing not yet completed"
        }
    
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    return results

@app.get("/api/models/list")
async def list_models():
    """List all uploaded models"""
    models = []
    
    for metadata_file in UPLOAD_DIR.glob("*_metadata.json"):
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        results_file = RESULTS_DIR / f"{metadata['model_id']}_results.json"
        has_results = results_file.exists()
        
        models.append({
            **metadata,
            "has_results": has_results
        })
    
    return {
        "status": "success",
        "total_models": len(models),
        "models": sorted(models, key=lambda x: x['upload_time'], reverse=True)
    }

@app.get("/api/metrics/dashboard")
async def get_dashboard_metrics():
    """Get aggregated metrics"""
    try:
        all_results = []
        
        for results_file in RESULTS_DIR.glob("*_results.json"):
            with open(results_file, 'r') as f:
                results = json.load(f)
            all_results.append(results)
        
        all_results = sorted(all_results, key=lambda x: x.get('timestamp', ''), reverse=True)
        
        if all_results:
            avg_accuracy = np.mean([r.get('metrics', {}).get('accuracy', 0) for r in all_results])
            avg_f1 = np.mean([r.get('metrics', {}).get('f1_score', 0) for r in all_results])
            drift_count = sum(1 for r in all_results if r.get('drift_analysis', {}).get('drift_detected', False))
        else:
            avg_accuracy = avg_f1 = drift_count = 0
        
        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": len(all_results),
                "average_accuracy": float(avg_accuracy),
                "average_f1_score": float(avg_f1),
                "models_with_drift": drift_count,
                "health_status": "healthy" if avg_accuracy > 0.7 else "warning"
            },
            "latest_models": all_results[:5]
        }
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

# ============================================================================
# BACKGROUND TASKS
# ============================================================================

def run_comprehensive_test(model_id: str, model_path: Path):
    """Test model for degradation"""
    start_time = datetime.now()
    
    try:
        print(f"\n{'='*60}")
        print(f"🧪 Testing model: {model_id}")
        print(f"{'='*60}")
        
        # Load model
        model = testing_engine.load_model(model_path)
        
        # Get/generate test data (passes model for feature matching)
        X_test, y_test, data_source = testing_engine.get_test_data(model)
        
        print(f"📊 Test data: {X_test.shape[0]} samples, {X_test.shape[1]} features")
        print(f"📦 Data source: {data_source}")
        
        # Run tests
        metrics = testing_engine.test_model_performance(model, X_test, y_test)
        feature_importance = testing_engine.analyze_feature_importance(model, X_test)
        drift_analysis = testing_engine.detect_data_drift(model, X_test, y_test)
        
        # Generate recommendations
        recommendations = []
        
        if data_source == "auto_generated":
            recommendations.append("ℹ️ Using auto-generated test data. Upload real data for accurate results.")
        
        if metrics['accuracy'] < 0.7:
            recommendations.append("⚠️ Model accuracy below 70% - possible degradation")
        
        if drift_analysis.drift_detected:
            recommendations.append(f"⚠️ Data drift detected in {len(drift_analysis.affected_features)} features")
        
        if metrics['accuracy'] >= 0.7 and not drift_analysis.drift_detected:
            recommendations.append("✅ Model performing well, no degradation detected")
        
        test_duration = (datetime.now() - start_time).total_seconds()
        
        # Save results
        results = {
            "model_id": model_id,
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
            "feature_importance": feature_importance,
            "drift_analysis": drift_analysis.dict(),
            "recommendations": recommendations,
            "test_duration_seconds": test_duration,
            "data_source": data_source,
            "status": "success"
        }
        
        results_file = RESULTS_DIR / f"{model_id}_results.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ Test completed in {test_duration:.2f}s")
        print(f"   Accuracy: {metrics['accuracy']:.2%}")
        print(f"   Data source: {data_source}")
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}\n")
        
        error_result = {
            "model_id": model_id,
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
            "data_source": "none"
        }
        
        results_file = RESULTS_DIR / f"{model_id}_results.json"
        with open(results_file, 'w') as f:
            json.dump(error_result, f, indent=2)

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("🚀 Starting ML Monitoring Dashboard Backend (v2.0)...")
    print(f"📁 Models: {UPLOAD_DIR.absolute()}")
    print(f"📊 Results: {RESULTS_DIR.absolute()}")
    print(f"📥 User Data: {DATA_UPLOAD_DIR.absolute()}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
