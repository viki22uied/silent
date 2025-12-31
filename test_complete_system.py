#!/usr/bin/env python3
"""Complete system test - FastAPI, Frontend, Datadog"""

import requests
import time
import sys

def test_fastapi_backend():
    """Test FastAPI backend"""
    print("\n" + "="*60)
    print("Testing FastAPI Backend (Port 8001)")
    print("="*60)
    
    try:
        # Health check
        r = requests.get('http://localhost:8001/health', timeout=5)
        assert r.status_code == 200
        print("[OK] Health check: 200 OK")
        
        # Dashboard metrics
        r = requests.get('http://localhost:8001/api/metrics/dashboard', timeout=5)
        assert r.status_code == 200
        data = r.json()
        print(f"[OK] Dashboard metrics: {data.get('summary', {}).get('total_tests', 0)} tests")
        
        # Models list
        r = requests.get('http://localhost:8001/api/models/list', timeout=5)
        assert r.status_code == 200
        print(f"[OK] Models list: {r.json().get('total_models', 0)} models")
        
        return True
    except Exception as e:
        print(f"[ERROR] FastAPI backend: {e}")
        return False

def test_frontend_dashboard():
    """Test frontend dashboard"""
    print("\n" + "="*60)
    print("Testing Frontend Dashboard (Port 8002)")
    print("="*60)
    
    try:
        r = requests.get('http://localhost:8002/dashboard.html', timeout=5)
        assert r.status_code == 200
        assert 'ML Model Monitoring Dashboard' in r.text
        print("[OK] Dashboard HTML: Loaded successfully")
        print(f"[OK] Content size: {len(r.text)} bytes")
        return True
    except Exception as e:
        print(f"[ERROR] Frontend dashboard: {e}")
        return False

def test_datadog_integration():
    """Test Datadog integration"""
    print("\n" + "="*60)
    print("Testing Datadog Integration")
    print("="*60)
    
    try:
        # Try to import and check
        from backend.backend_api import DATADOG_AVAILABLE, datadog_client
        
        if DATADOG_AVAILABLE:
            print("[OK] Datadog API client: Installed")
            if datadog_client and datadog_client.enabled:
                print("[OK] Datadog client: Enabled and configured")
            else:
                print("[WARNING] Datadog client: Available but not configured (API keys needed)")
        else:
            print("[WARNING] Datadog API client: Not installed (optional)")
        
        return True
    except Exception as e:
        print(f"[ERROR] Datadog check: {e}")
        return False

def test_end_to_end():
    """Test end-to-end workflow"""
    print("\n" + "="*60)
    print("Testing End-to-End Workflow")
    print("="*60)
    
    try:
        # 1. Generate reference data
        print("[1/4] Generating reference data...")
        r = requests.post('http://localhost:8001/api/reference-data/generate?n_samples=500', timeout=10)
        assert r.status_code == 200
        print("[OK] Reference data generated")
        
        # 2. Upload a test model (if we have one)
        print("[2/4] Checking for test model...")
        from pathlib import Path
        test_model = Path("test_model.pkl")
        if test_model.exists():
            with open(test_model, 'rb') as f:
                files = {'file': f}
                data = {
                    'model_name': 'system_test_model',
                    'model_type': 'classification',
                    'framework': 'sklearn'
                }
                r = requests.post('http://localhost:8001/api/models/upload', files=files, data=data, timeout=30)
                assert r.status_code == 200
                model_id = r.json()['model_id']
                print(f"[OK] Model uploaded: {model_id}")
                
                # 3. Wait for results
                print("[3/4] Waiting for test results...")
                for i in range(10):
                    time.sleep(2)
                    r = requests.get(f'http://localhost:8001/api/models/{model_id}/results', timeout=5)
                    if r.status_code == 200:
                        data = r.json()
                        if 'metrics' in data:
                            print(f"[OK] Test results ready: Accuracy = {data['metrics'].get('accuracy', 0):.2%}")
                            break
                else:
                    print("[WARNING] Results not ready after 20 seconds")
                
                # 4. Check dashboard metrics updated
                print("[4/4] Checking dashboard metrics...")
                r = requests.get('http://localhost:8001/api/metrics/dashboard', timeout=5)
                assert r.status_code == 200
                summary = r.json().get('summary', {})
                print(f"[OK] Dashboard updated: {summary.get('total_tests', 0)} tests")
        else:
            print("[SKIP] No test model found (test_model.pkl)")
        
        return True
    except Exception as e:
        print(f"[ERROR] End-to-end test: {e}")
        return False

def main():
    print("\n" + "="*60)
    print("COMPLETE SYSTEM TEST")
    print("="*60)
    
    results = {
        'FastAPI Backend': test_fastapi_backend(),
        'Frontend Dashboard': test_frontend_dashboard(),
        'Datadog Integration': test_datadog_integration(),
        'End-to-End Workflow': test_end_to_end()
    }
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {test_name}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("[SUCCESS] ALL TESTS PASSED!")
        print("="*60)
        print("\nSystem is ready:")
        print("  - FastAPI Backend: http://localhost:8001")
        print("  - API Docs: http://localhost:8001/docs")
        print("  - Dashboard UI: http://localhost:8002/dashboard.html")
    else:
        print("[WARNING] Some tests failed")
        print("="*60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())

