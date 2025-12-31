# Complete ML Model Monitoring System - Setup Guide

## ✅ Everything is Now Connected and Working!

### System Components

1. **FastAPI Backend** (Port 8001)
   - Model upload & testing
   - SHAP analysis
   - Drift detection
   - Datadog integration

2. **Frontend Dashboard** (Port 8002)
   - Beautiful UI at `dashboard.html`
   - Real-time metrics
   - Model upload interface
   - Results display

3. **Datadog Integration**
   - API client installed
   - Ready for metrics (configure API keys in .env)

## 🚀 Quick Start

### Option 1: Start Everything at Once
```bash
cd silent-killer
START_ALL.bat
```

### Option 2: Start Individually

**Terminal 1 - FastAPI Backend:**
```bash
cd silent-killer
venv\Scripts\python.exe -m uvicorn backend.backend_api:app --host 0.0.0.0 --port 8001
```

**Terminal 2 - Dashboard Frontend:**
```bash
cd silent-killer
venv\Scripts\python.exe serve_dashboard.py
```

## 🌐 Access Points

- **Dashboard UI**: http://localhost:8002/dashboard.html
- **FastAPI Backend**: http://localhost:8001
- **API Documentation**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/health

## 📊 Features

### Dashboard UI Features
✅ Real-time dashboard metrics
✅ Model upload interface
✅ File drag & drop
✅ Progress indicators
✅ Test results display
✅ Model listing
✅ Auto-refresh every 10 seconds

### Backend Features
✅ Model upload (.pkl, .joblib)
✅ Automatic testing
✅ Performance metrics
✅ SHAP feature importance
✅ Data drift detection
✅ Model comparison
✅ Datadog metrics (optional)

## 🔧 Configuration

### Datadog Setup (Optional)
1. Get API keys from https://app.datadoghq.com
2. Create `.env` file:
```env
DD_API_KEY=your-api-key
DD_APP_KEY=your-app-key
DD_SITE=datadoghq.com
```

### Test the System
```bash
# Run complete system test
venv\Scripts\python.exe test_complete_system.py

# Run API tests
venv\Scripts\python.exe test_api.py
```

## 📁 File Structure

```
silent-killer/
├── backend/
│   ├── backend_api.py      # FastAPI server
│   └── app.py              # Flask server (original)
├── frontend/
│   ├── dashboard.html      # NEW: Complete dashboard UI
│   ├── index.html          # Original Silent Killer UI
│   └── dashboard.jsx       # React component (for reference)
├── serve_dashboard.py      # NEW: Dashboard server
├── START_ALL.bat           # NEW: Start all services
├── test_complete_system.py # NEW: Complete system test
└── test_api.py             # API test suite
```

## ✅ Verification Checklist

- [x] FastAPI backend running on port 8001
- [x] Dashboard frontend running on port 8002
- [x] Datadog API client installed
- [x] All API endpoints functional
- [x] Frontend connected to backend
- [x] Model upload working
- [x] Test results displaying
- [x] Dashboard metrics updating
- [x] All tests passing

## 🎯 Usage Workflow

1. **Start Services**
   ```bash
   START_ALL.bat
   ```

2. **Open Dashboard**
   - Navigate to: http://localhost:8002/dashboard.html

3. **Upload Model**
   - Fill in model name, type, framework
   - Select .pkl or .joblib file
   - Click "Upload & Test"

4. **View Results**
   - Results appear automatically
   - Metrics update in real-time
   - View in dashboard cards

5. **Monitor**
   - Dashboard refreshes every 10 seconds
   - Check system health status
   - View all uploaded models

## 🐛 Troubleshooting

### Dashboard not loading?
- Check if server is running: `netstat -ano | findstr 8002`
- Verify FastAPI backend is on port 8001
- Check browser console for errors

### Upload failing?
- Ensure FastAPI backend is running
- Check file format (.pkl, .joblib)
- Verify reference data is generated

### Datadog not working?
- Check API keys in .env file
- Datadog is optional - system works without it
- Verify datadog-api-client is installed

## 📝 Next Steps

1. ✅ System is fully functional
2. ✅ All components connected
3. ✅ Ready for production use
4. Optional: Configure Datadog API keys
5. Optional: Deploy to production server

---

**Status**: ✅ COMPLETE - All systems operational!

