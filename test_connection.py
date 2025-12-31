#!/usr/bin/env python3
"""Test script to verify backend and frontend connections"""

import requests
import time
import sys

def test_backend():
    """Test backend API connection"""
    print("=" * 60)
    print("Testing Backend Connection (Port 5003)")
    print("=" * 60)
    
    try:
        # Test health endpoint
        r = requests.get('http://localhost:5003/api/health', timeout=5)
        print(f"[OK] Health Check: Status {r.status_code}")
        print(f"   Response: {r.json()}")
        return True
    except requests.exceptions.ConnectionError:
        print("[ERROR] Backend not running on port 5003")
        print("   Start it with: python backend/app.py")
        return False
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        print(f"   Response text: {r.text if 'r' in locals() else 'N/A'}")
        return False

def test_frontend():
    """Test frontend server connection"""
    print("\n" + "=" * 60)
    print("Testing Frontend Connection (Port 8000)")
    print("=" * 60)
    
    try:
        r = requests.get('http://localhost:8000', timeout=5)
        print(f"[OK] Frontend: Status {r.status_code}")
        print(f"   Content length: {len(r.text)} bytes")
        if 'Silent Killer' in r.text:
            print("   [OK] Frontend content loaded correctly")
        return True
    except requests.exceptions.ConnectionError:
        print("[ERROR] Frontend not running on port 8000")
        print("   Start it with: python serve.py")
        return False
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints"""
    print("\n" + "=" * 60)
    print("Testing API Endpoints")
    print("=" * 60)
    
    endpoints = [
        ('GET', '/api/health'),
        ('GET', '/api/status'),
        ('GET', '/api/alerts'),
    ]
    
    for method, endpoint in endpoints:
        try:
            url = f'http://localhost:5003{endpoint}'
            if method == 'GET':
                r = requests.get(url, timeout=5)
            else:
                r = requests.post(url, json={}, timeout=5)
            
            status_icon = "[OK]" if r.status_code < 400 else "[WARNING]"
            print(f"{status_icon} {method} {endpoint}: {r.status_code}")
            if r.status_code >= 400:
                print(f"   Response: {r.text[:100]}")
        except Exception as e:
            print(f"[ERROR] {method} {endpoint}: Error - {e}")

if __name__ == '__main__':
    print("\nSilent Killer - Connection Test\n")
    
    backend_ok = test_backend()
    frontend_ok = test_frontend()
    
    if backend_ok:
        test_api_endpoints()
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Backend (5003):  {'[OK] Running' if backend_ok else '[ERROR] Not Running'}")
    print(f"Frontend (8000): {'[OK] Running' if frontend_ok else '[ERROR] Not Running'}")
    
    if backend_ok and frontend_ok:
        print("\n[SUCCESS] All services are running!")
        print("   Open http://localhost:8000 in your browser")
    else:
        print("\n[WARNING] Some services are not running")
        print("   Use START.bat to start all services")
    
    sys.exit(0 if (backend_ok and frontend_ok) else 1)

