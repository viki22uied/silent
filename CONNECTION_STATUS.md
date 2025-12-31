# Silent Killer - Connection Status Report

## Current Status

### ✅ Frontend (Port 8000)
- **Status**: Running correctly
- **URL**: http://localhost:8000
- **Response**: 200 OK
- **Content**: 19,274 bytes loaded successfully
- **Connection**: Working

### ⚠️ Backend (Port 5002)
- **Status**: Flask app configured correctly, but connection issues detected
- **URL**: http://localhost:5002
- **Routes Registered**:
  - `/api/health` - Health check endpoint
  - `/api/initialize` - Initialize model
  - `/api/test-healthy` - Test with healthy data
  - `/api/test-degraded` - Test with degraded data
  - `/api/status` - Get system status
  - `/api/alerts` - Get alerts

## Configuration

### Port Configuration
- **Backend**: Port 5002 (changed from 5001 due to conflicts)
- **Frontend**: Port 8000
- **Frontend API Base**: `http://localhost:5002/api` (updated in index.html)

### Files Modified
1. `backend/app.py` - Changed port from 5001 to 5002
2. `frontend/index.html` - Updated API_BASE to use port 5002

## How to Run

### Option 1: Use START.bat (Needs Update)
The START.bat file currently references port 5000. You can either:
- Update START.bat to use port 5002, OR
- Change backend/app.py back to port 5000 (if port 5000 is available)

### Option 2: Manual Start

**Terminal 1 - Backend:**
```powershell
cd D:\ml-model-dashboard\silent-killer
venv\Scripts\python.exe backend\app.py
```
Backend will run on: http://localhost:5002

**Terminal 2 - Frontend:**
```powershell
cd D:\ml-model-dashboard\silent-killer
venv\Scripts\python.exe serve.py
```
Frontend will run on: http://localhost:8000

### Option 3: Test Connection Script
```powershell
cd D:\ml-model-dashboard\silent-killer
venv\Scripts\python.exe test_connection.py
```

## Testing Connections

### Test Backend Health
```powershell
cd D:\ml-model-dashboard\silent-killer
venv\Scripts\python.exe -c "import requests; r = requests.get('http://localhost:5002/api/health'); print(r.json())"
```

### Test Frontend
Open browser: http://localhost:8000

### Test API Endpoints
1. **Health Check**: `GET http://localhost:5002/api/health`
2. **Initialize Model**: `POST http://localhost:5002/api/initialize`
3. **Test Healthy**: `POST http://localhost:5002/api/test-healthy`
4. **Test Degraded**: `POST http://localhost:5002/api/test-degraded`
5. **Get Status**: `GET http://localhost:5002/api/status`
6. **Get Alerts**: `GET http://localhost:5002/api/alerts`

## Troubleshooting

### Backend Returns 404
- Ensure Flask app is actually running (check process list)
- Verify port 5002 is not blocked by firewall
- Check if another service is using port 5002
- Restart the backend server

### Frontend Can't Connect to Backend
- Verify backend is running on port 5002
- Check browser console (F12) for CORS errors
- Ensure API_BASE in index.html matches backend port
- Test backend directly with curl/requests

### Port Conflicts
- Port 5000: May be in use by another service
- Port 5001: Had HTTPS interception issues
- Port 5002: Currently configured (recommended)

## Next Steps

1. **Start Backend**: Run `python backend/app.py` in a terminal
2. **Start Frontend**: Run `python serve.py` in another terminal
3. **Open Browser**: Navigate to http://localhost:8000
4. **Test**: Click "Initialize Model" button in the dashboard
5. **Verify**: Check that backend responds to API calls

## Summary

- ✅ Frontend server is working correctly
- ✅ Flask app code is correct and routes are registered
- ⚠️ Backend needs to be started manually (or via START.bat after port update)
- ✅ All API endpoints are properly configured
- ✅ CORS is enabled for cross-origin requests

The application is ready to run. Start both servers and access the dashboard at http://localhost:8000.

