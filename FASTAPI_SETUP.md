# FastAPI ML Model Monitoring Dashboard - Setup Guide

## Quick Start (5 Minutes)

### 1. Install Dependencies

```bash
cd silent-killer
venv\Scripts\pip install -r requirements.txt
```

### 2. Start Backend Server

```bash
cd silent-killer
venv\Scripts\python.exe backend\backend_api.py
```

Backend will run on: **http://localhost:8001**

### 3. Generate Reference Data

```bash
# In new terminal
curl -X POST "http://localhost:8001/api/reference-data/generate?n_samples=2000"
```

### 4. Test the API

```bash
# Health check
curl http://localhost:8001/health

# Run full test suite
venv\Scripts\python.exe test_api.py
```

## API Endpoints

### Health Check
```
GET /health
```

### Upload Model
```
POST /api/models/upload
Content-Type: multipart/form-data

Parameters:
- file: Model file (.pkl, .joblib)
- model_name: Name of the model
- model_type: classification or regression
- framework: sklearn, tensorflow, pytorch
```

### Get Test Results
```
GET /api/models/{model_id}/results
```

### List All Models
```
GET /api/models/list
```

### Dashboard Metrics
```
GET /api/metrics/dashboard
```

### Generate Reference Data
```
POST /api/reference-data/generate?n_samples=1000
```

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## Configuration

Create a `.env` file (copy from `.env.example`):

```env
DD_API_KEY=your-datadog-api-key
DD_APP_KEY=your-datadog-app-key
API_PORT=8001
```

## Features

✅ Model Upload & Validation
✅ Automatic Performance Testing
✅ SHAP Feature Importance Analysis
✅ Data Drift Detection (PSI & KS tests)
✅ Model Comparison (vs production)
✅ Datadog Integration
✅ Background Task Processing
✅ Real-time Results Polling

## Directory Structure

```
silent-killer/
├── backend/
│   └── backend_api.py      # FastAPI server
├── uploaded_models/         # Uploaded model files
├── test_results/            # Test results JSON
├── reference_data/          # Reference dataset
├── config.py                # Configuration
├── utils.py                 # Utility functions
└── test_api.py              # API test suite
```

## Troubleshooting

### Port Already in Use
Change port in `backend/backend_api.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8002)
```

### Datadog Not Working
- Check API keys in `.env`
- Datadog features are optional - system works without them

### Reference Data Missing
Run:
```bash
curl -X POST "http://localhost:8001/api/reference-data/generate?n_samples=2000"
```

## Next Steps

1. Upload a model via API or frontend
2. View results in dashboard
3. Compare with production model
4. Monitor metrics in Datadog

For React frontend integration, see the `frontend/dashboard.jsx` component.

