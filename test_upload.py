import requests
import time

BASE_URL = "http://localhost:8001"
MODEL_FILE = "telecom_churn_model.joblib"  # Using our existing compatible model
MODEL_NAME = "degradation_test"

def test_model_upload():
    """Test model upload and auto-testing"""
    
    print("=" * 70)
    print("TESTING: Model Upload + Auto-Test")
    print("=" * 70)
    
    # Upload model
    print("\n1. Uploading model...")
    try:
        with open(MODEL_FILE, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/api/models/upload",
                files={'file': f},
                data={
                    'model_name': MODEL_NAME,
                    'model_type': 'classification',
                    'framework': 'sklearn'
                }
            )
        
        if response.status_code != 200:
            print(f"❌ Upload failed: {response.json()}")
            return
        
        result = response.json()
        model_id = result['model_id']
        print(f"✅ Model uploaded: {model_id}")
        
        # Wait for testing to complete
        print("\n2. Waiting for test results...")
        max_attempts = 12  # 60 seconds max
        attempt = 0
        
        while attempt < max_attempts:
            time.sleep(2)
            attempt += 1
            
            response = requests.get(f"{BASE_URL}/api/models/{model_id}/results")
            
            if response.status_code == 200:
                results = response.json()
                
                if results.get('status') == 'success':
                    print(f"✅ Test completed!\n")
                    
                    # Display results
                    print("=" * 70)
                    print("DEGRADATION TEST RESULTS")
                    print("=" * 70)
                    
                    print(f"\n📊 Data Source: {results['data_source']}")
                    print(f"⏱️  Test Duration: {results['test_duration_seconds']:.2f}s")
                    
                    print(f"\n🎯 Performance Metrics:")
                    metrics = results['metrics']
                    print(f"   Accuracy:  {metrics['accuracy']:.2%}")
                    print(f"   Precision: {metrics.get('precision', 0):.2%}")
                    print(f"   Recall:    {metrics.get('recall', 0):.2%}")
                    print(f"   F1 Score:  {metrics.get('f1_score', 0):.2%}")
                    
                    if results.get('feature_importance'):
                        print(f"\n⭐ Top Features:")
                        for i, (feat, imp) in enumerate(list(results['feature_importance'].items())[:5], 1):
                            print(f"   {i}. {feat}: {imp:.4f}")
                    
                    drift = results['drift_analysis']
                    print(f"\n📉 Drift Analysis:")
                    print(f"   Drift Detected: {'Yes' if drift['drift_detected'] else 'No'}")
                    print(f"   Severity: {drift['severity']}")
                    
                    print(f"\n💡 Recommendations:")
                    for rec in results['recommendations']:
                        print(f"   {rec}")
                    
                    print("\n" + "=" * 70)
                    return
                
                elif results.get('status') == 'error':
                    print(f"❌ Test failed: {results.get('error')}")
                    return
            
            print(f"   Still testing... ({attempt * 2}s)")
        
        print("⚠️ Test timeout - check backend logs")
        
    except FileNotFoundError:
        print(f"❌ Error: Model file '{MODEL_FILE}' not found. Please verify the path.")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_model_upload()
