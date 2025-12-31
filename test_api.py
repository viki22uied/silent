#!/usr/bin/env python3
"""Test script to verify FastAPI backend connections"""

import requests
import json
from pathlib import Path
import time
import sys

BASE_URL = "http://localhost:8001"

def test_health():
    """Test health endpoint"""
    print("\n[TEST] Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 200

def test_generate_reference_data():
    """Generate reference data for testing"""
    print("\n[TEST] Generating reference data...")
    response = requests.post(
        f"{BASE_URL}/api/reference-data/generate",
        params={"n_samples": 1000}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 200

def create_test_model(model_path: str = "test_model.pkl"):
    """Create a simple test model"""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.datasets import make_classification
    import pickle
    
    X, y = make_classification(n_samples=100, n_features=20, n_informative=15)
    model = RandomForestClassifier(n_estimators=10, random_state=42)
    model.fit(X, y)
    
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    print(f"[OK] Created test model: {model_path}")

def test_upload_model(model_path: str = "test_model.pkl"):
    """Test model upload"""
    print(f"\n[TEST] Testing model upload ({model_path})...")
    
    # First, create a test model if it doesn't exist
    if not Path(model_path).exists():
        print(f"Creating test model at {model_path}...")
        create_test_model(model_path)
    
    with open(model_path, 'rb') as f:
        files = {'file': f}
        data = {
            'model_name': 'test_model',
            'model_type': 'classification',
            'framework': 'sklearn'
        }
        response = requests.post(
            f"{BASE_URL}/api/models/upload",
            files=files,
            data=data
        )
    
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    assert response.status_code == 200
    return result.get('model_id')

def test_get_results(model_id: str):
    """Test getting test results"""
    print(f"\n[TEST] Getting results for {model_id}...")
    
    # Wait for results to be ready
    for i in range(10):
        response = requests.get(f"{BASE_URL}/api/models/{model_id}/results")
        if response.status_code == 200:
            data = response.json()
            if 'metrics' in data:
                print(f"[OK] Results ready!")
                print(f"Accuracy: {data['metrics'].get('accuracy', 'N/A')}")
                return data
        
        print(f"Waiting for results... ({i+1}/10)")
        time.sleep(2)
    
    print("[WARNING] Results not ready yet")
    return None

def test_list_models():
    """Test listing models"""
    print("\n[TEST] Listing all models...")
    response = requests.get(f"{BASE_URL}/api/models/list")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Total models: {data.get('total_models', 0)}")
    print(f"Models: {json.dumps(data.get('models', [])[:2], indent=2)}")

def test_dashboard_metrics():
    """Test dashboard metrics"""
    print("\n[TEST] Getting dashboard metrics...")
    response = requests.get(f"{BASE_URL}/api/metrics/dashboard")
    print(f"Status: {response.status_code}")
    data = response.json()
    if 'summary' in data:
        print(f"Summary: {json.dumps(data['summary'], indent=2)}")

def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("ML MONITORING DASHBOARD - API TEST SUITE")
    print("=" * 60)
    
    try:
        test_health()
        test_generate_reference_data()
        time.sleep(2)  # Wait for reference data generation
        
        model_id = test_upload_model()
        time.sleep(3)  # Wait for model testing
        
        test_get_results(model_id)
        test_list_models()
        test_dashboard_metrics()
        
        print("\n" + "=" * 60)
        print("[SUCCESS] ALL TESTS PASSED!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n[ERROR] TEST FAILED: {str(e)}")
        raise

if __name__ == "__main__":
    run_all_tests()

