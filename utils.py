# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

import os
import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# FILE HANDLING UTILITIES
# ============================================================================

def calculate_file_hash(file_path: Path) -> str:
    """Calculate MD5 hash of file"""
    hash_md5 = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def get_file_size_mb(file_path: Path) -> float:
    """Get file size in MB"""
    return file_path.stat().st_size / (1024 * 1024)

def cleanup_old_files(directory: Path, days: int = 7):
    """Remove files older than specified days"""
    cutoff_time = datetime.now() - timedelta(days=days)
    removed_count = 0
    
    for file_path in directory.glob('*'):
        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        if file_time < cutoff_time:
            file_path.unlink()
            removed_count += 1
            logger.info(f"Deleted old file: {file_path}")
    
    return removed_count

# ============================================================================
# DATA UTILITIES
# ============================================================================

def load_csv_safely(file_path: Path, max_rows: int = 10000) -> Optional[pd.DataFrame]:
    """Load CSV with error handling and row limit"""
    try:
        df = pd.read_csv(file_path, nrows=max_rows)
        logger.info(f"Loaded {len(df)} rows from {file_path}")
        return df
    except Exception as e:
        logger.error(f"Error loading CSV: {str(e)}")
        return None

def validate_data_shape(X: pd.DataFrame, expected_features: int = None) -> bool:
    """Validate data shape consistency"""
    if X is None or X.empty:
        logger.warning("Data is empty")
        return False
    
    if expected_features and X.shape[1] != expected_features:
        logger.warning(f"Feature mismatch: expected {expected_features}, got {X.shape[1]}")
        return False
    
    return True

# ============================================================================
# METRICS UTILITIES
# ============================================================================

def format_percentage(value: float, decimals: int = 2) -> str:
    """Format value as percentage string"""
    return f"{value * 100:.{decimals}f}%"

def round_metrics(metrics: Dict[str, float], decimals: int = 4) -> Dict[str, float]:
    """Round all metric values"""
    return {k: round(v, decimals) if isinstance(v, float) else v 
            for k, v in metrics.items()}

def calculate_improvement(new_value: float, baseline_value: float) -> float:
    """Calculate percentage improvement"""
    if baseline_value == 0:
        return 0
    return ((new_value - baseline_value) / abs(baseline_value)) * 100

# ============================================================================
# RESULTS MANAGEMENT
# ============================================================================

def save_json_results(file_path: Path, data: Dict[str, Any]):
    """Save results to JSON with error handling"""
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"Saved results to {file_path}")
    except Exception as e:
        logger.error(f"Error saving results: {str(e)}")

def load_json_results(file_path: Path) -> Optional[Dict[str, Any]]:
    """Load results from JSON"""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading results: {str(e)}")
        return None

def archive_old_results(results_dir: Path, archive_dir: Path = None, days: int = 30):
    """Archive results older than specified days"""
    if archive_dir is None:
        archive_dir = results_dir / 'archive'
    
    archive_dir.mkdir(exist_ok=True)
    cutoff_time = datetime.now() - timedelta(days=days)
    archived_count = 0
    
    for file_path in results_dir.glob('*_results.json'):
        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        if file_time < cutoff_time:
            import shutil
            shutil.move(str(file_path), str(archive_dir / file_path.name))
            archived_count += 1
    
    logger.info(f"Archived {archived_count} old results")
    return archived_count

# ============================================================================
# VALIDATION UTILITIES
# ============================================================================

def is_valid_model_file(file_path: Path) -> bool:
    """Check if file is a valid model file"""
    from config import ALLOWED_EXTENSIONS
    return file_path.suffix.lower() in ALLOWED_EXTENSIONS

def is_valid_model_id(model_id: str) -> bool:
    """Validate model ID format"""
    # Model IDs should be alphanumeric with underscores
    return bool(model_id and all(c.isalnum() or c == '_' for c in model_id))

# ============================================================================
# TESTING UTILITIES
# ============================================================================

def generate_sample_data(n_samples: int = 1000, n_features: int = 20, 
                         random_state: int = 42) -> tuple:
    """Generate synthetic test data"""
    np.random.seed(random_state)
    
    X = np.random.randn(n_samples, n_features)
    weights = np.random.randn(n_features)
    y = (X @ weights > 0).astype(int)
    
    feature_names = [f"feature_{i}" for i in range(n_features)]
    X_df = pd.DataFrame(X, columns=feature_names)
    y_df = pd.DataFrame(y, columns=['target'])
    
    return X_df, y_df

def create_drift_data(X_ref: pd.DataFrame, drift_magnitude: float = 0.5) -> pd.DataFrame:
    """Create synthetic drift data for testing"""
    X_drift = X_ref.copy()
    
    # Add drift to random features
    n_drift_features = max(1, int(len(X_drift.columns) * 0.3))
    drift_cols = np.random.choice(X_drift.columns, n_drift_features, replace=False)
    
    for col in drift_cols:
        X_drift[col] = X_drift[col] + np.random.normal(drift_magnitude, 0.1, len(X_drift))
    
    return X_drift

