# ============================================================================
# CONFIGURATION MODULE
# ============================================================================

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ============================================================================
# PATHS
# ============================================================================

PROJECT_ROOT = Path(__file__).parent
UPLOAD_DIR = Path(os.getenv('UPLOAD_DIR', './uploaded_models'))
RESULTS_DIR = Path(os.getenv('RESULTS_DIR', './test_results'))
REFERENCE_DATA_DIR = Path(os.getenv('REFERENCE_DATA_DIR', './reference_data'))

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)
REFERENCE_DATA_DIR.mkdir(exist_ok=True)

# ============================================================================
# DATADOG
# ============================================================================

DATADOG_API_KEY = os.getenv('DD_API_KEY')
DATADOG_APP_KEY = os.getenv('DD_APP_KEY')
DATADOG_SITE = os.getenv('DD_SITE', 'datadoghq.com')
DATADOG_ENABLED = bool(DATADOG_API_KEY and DATADOG_API_KEY != 'your-api-key-here')

# ============================================================================
# API
# ============================================================================

API_HOST = os.getenv('API_HOST', '0.0.0.0')
API_PORT = int(os.getenv('API_PORT', '8001'))
API_DEBUG = os.getenv('API_DEBUG', 'False').lower() == 'true'
API_WORKERS = int(os.getenv('API_WORKERS', '4'))

# ============================================================================
# FILE HANDLING
# ============================================================================

ALLOWED_EXTENSIONS = {'.pkl', '.joblib', '.pickle', '.h5', '.pt', '.pth'}
MAX_UPLOAD_SIZE_MB = 500  # Maximum file size: 500MB

# ============================================================================
# MODEL TESTING
# ============================================================================

MAX_SAMPLES_FOR_SHAP = int(os.getenv('MAX_SAMPLES_FOR_SHAP', '500'))
BATCH_SIZE = int(os.getenv('BATCH_SIZE', '256'))
TEST_TIMEOUT_SECONDS = int(os.getenv('TEST_TIMEOUT_SECONDS', '300'))

# ============================================================================
# DRIFT DETECTION
# ============================================================================

DRIFT_PSI_THRESHOLD = 0.2  # PSI > 0.2 indicates drift
DRIFT_KS_P_VALUE = 0.05    # KS test p-value threshold
N_DRIFT_BINS = 10           # Number of bins for PSI calculation

# ============================================================================
# FEATURE IMPORTANCE
# ============================================================================

MAX_FEATURES_TO_SHOW = 10
SHAP_SAMPLE_SIZE = 100

# ============================================================================
# LOGGING
# ============================================================================

LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

