#!/usr/bin/env python3
"""Quick system verification"""

import requests
import sys

def verify():
    print("\n" + "="*60)
    print("SYSTEM VERIFICATION")
    print("="*60)
    
    # Test FastAPI
    try:
        r = requests.get('http://localhost:8001/health', timeout=3)
        if r.status_code == 200:
            data = r.json()
            print(f"[OK] FastAPI Backend: {r.status_code} - {data['status']}")
        else:
            print(f"[ERROR] FastAPI Backend: {r.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] FastAPI Backend: {e}")
        return False
    
    # Test Dashboard
    try:
        r = requests.get('http://localhost:8002/dashboard.html', timeout=5)
        if r.status_code == 200:
            print(f"[OK] Dashboard Frontend: {r.status_code} - {len(r.text)} bytes")
        else:
            print(f"[ERROR] Dashboard Frontend: {r.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] Dashboard Frontend: {e}")
        return False
    
    # Test Metrics
    try:
        r = requests.get('http://localhost:8001/api/metrics/dashboard', timeout=3)
        if r.status_code == 200:
            data = r.json()
            print(f"[OK] Dashboard Metrics: {data['summary']['total_tests']} tests")
        else:
            print(f"[WARNING] Dashboard Metrics: {r.status_code}")
    except Exception as e:
        print(f"[WARNING] Dashboard Metrics: {e}")
    
    print("\n" + "="*60)
    print("[SUCCESS] ALL SYSTEMS OPERATIONAL")
    print("="*60)
    print("\nAccess Points:")
    print("  - Dashboard: http://localhost:8002/dashboard.html")
    print("  - API Docs: http://localhost:8001/docs")
    print("  - Backend: http://localhost:8001")
    print("\nReady to upload models!")
    
    return True

if __name__ == "__main__":
    success = verify()
    sys.exit(0 if success else 1)

