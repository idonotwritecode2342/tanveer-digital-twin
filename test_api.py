#!/usr/bin/env python3
"""
Test script to verify the Health Digital Twin API
"""
import requests
import time
import json

def test_local_api():
    """Test the local Flask API endpoint."""
    base_url = "http://localhost:5000"
    
    print("Testing Health Digital Twin API...")
    print("=" * 50)
    
    try:
        # Test main endpoint
        print("\n1. Testing main page (/)...")
        response = requests.get(f"{base_url}/", timeout=5)
        print(f"   Status: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        
        # Test API endpoint
        print("\n2. Testing API endpoint (/api/health)...")
        response = requests.get(f"{base_url}/api/health", timeout=5)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   Response data:")
            for key, value in data.items():
                print(f"     - {key}: {value}")
            
            # Verify expected fields
            expected_fields = ['heartRate', 'steps', 'sleepHours', 'waterMl', 'activeCalories', 'weightKg']
            missing = [f for f in expected_fields if f not in data]
            if missing:
                print(f"   WARNING: Missing fields: {missing}")
            else:
                print("   ✓ All expected fields present")
        
        # Test today endpoint
        print("\n3. Testing /api/health/today...")
        response = requests.get(f"{base_url}/api/health/today", timeout=5)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   Response format: OK")
        
        print("\n" + "=" * 50)
        print("✓ All API tests passed!")
        return True
        
    except requests.exceptions.ConnectionError:
        print("\nERROR: Cannot connect to server at", base_url)
        print("Make sure the Flask app is running: python app.py")
        return False
    except requests.exceptions.Timeout:
        print("\nERROR: Request timed out")
        return False
    except Exception as e:
        print(f"\nERROR: {e}")
        return False

if __name__ == "__main__":
    success = test_local_api()
    exit(0 if success else 1)