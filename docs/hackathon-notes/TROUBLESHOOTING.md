# Troubleshooting Guide

## Common Model Loading Errors

### Error: "No module named 'numpy._core'"

**Problem**: Model was saved with a different NumPy version than what's installed.

**Solutions**:

1. **Upgrade NumPy** (Recommended):
   ```bash
   venv\Scripts\pip install --upgrade numpy
   ```

2. **Re-save your model** with current NumPy version:
   ```python
   import pickle
   import numpy as np
   
   # Load old model
   with open('old_model.pkl', 'rb') as f:
       model = pickle.load(f, encoding='latin1')
   
   # Re-save with current NumPy
   with open('new_model.pkl', 'wb') as f:
       pickle.dump(model, f, protocol=4)
   ```

3. **Use joblib instead** (Better compatibility):
   ```python
   import joblib
   joblib.dump(model, 'model.joblib')
   ```

### Error: "Model load error: ..."

**Check**:
- File format is .pkl, .joblib, or .pickle
- File is not corrupted
- Model is a scikit-learn compatible model
- Model has a `predict()` method

### Results Taking Too Long

**Possible Causes**:
1. **Large model file** - Processing takes time
2. **SHAP analysis** - Can be slow for large models
3. **Reference data size** - Large datasets take longer

**Solutions**:
- Wait up to 60 seconds (polling checks every 2 seconds)
- Click "Check Again" button if timeout message appears
- Check backend logs for actual errors
- For very large models, SHAP may timeout (this is non-critical)

## Frontend Issues

### Dashboard Not Loading

1. **Check servers are running**:
   ```bash
   netstat -ano | findstr "8001 8002"
   ```

2. **Check browser console** (F12) for errors

3. **Verify API connection**:
   - Open: http://localhost:8001/health
   - Should return: `{"status": "healthy", ...}`

### Results Not Showing

1. **Check if test completed**:
   - Look at backend logs
   - Check for error messages

2. **Verify model uploaded**:
   - Check "Recent Models" section
   - Model should have ✓ checkmark if tested

3. **Check for errors**:
   - Results section will show error if test failed
   - Error message explains the issue

## Backend Issues

### FastAPI Not Starting

1. **Check port availability**:
   ```bash
   netstat -ano | findstr "8001"
   ```

2. **Check dependencies**:
   ```bash
   venv\Scripts\pip install -r requirements.txt
   ```

3. **Check for import errors**:
   ```bash
   venv\Scripts\python.exe -c "from backend.backend_api import app; print('OK')"
   ```

### Reference Data Missing

Generate reference data:
```bash
curl -X POST "http://localhost:8001/api/reference-data/generate?n_samples=2000"
```

Or use Python:
```python
import requests
requests.post("http://localhost:8001/api/reference-data/generate?n_samples=2000")
```

## Performance Tips

1. **For faster testing**:
   - Use smaller reference datasets (500-1000 samples)
   - Disable SHAP if not needed (modify backend code)
   - Use .joblib format instead of .pkl

2. **For large models**:
   - Increase timeout in frontend (modify `maxAttempts` in dashboard.html)
   - Check backend logs for progress
   - Consider testing in batches

## Getting Help

1. **Check logs**:
   - FastAPI backend: Look at terminal output
   - Frontend: Browser console (F12)

2. **Test API directly**:
   ```bash
   # Health check
   curl http://localhost:8001/health
   
   # List models
   curl http://localhost:8001/api/models/list
   
   # Get results
   curl http://localhost:8001/api/models/{model_id}/results
   ```

3. **Run test suite**:
   ```bash
   venv\Scripts\python.exe test_api.py
   ```

## Quick Fixes

### Restart Everything
```bash
# Stop all servers (Ctrl+C in each terminal)
# Then restart:
START_ALL.bat
```

### Clear Old Results
```bash
# Delete test results
del silent-killer\test_results\*.json

# Delete uploaded models
del silent-killer\uploaded_models\*.pkl
del silent-killer\uploaded_models\*.joblib
```

### Reinstall Dependencies
```bash
venv\Scripts\pip install --upgrade -r requirements.txt
```

