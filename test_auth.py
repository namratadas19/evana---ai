#!/usr/bin/env python3
import requests
import json

def test_signup():
    print("🧪 Testing Signup...")
    data = {
        "name": "Test User",
        "email": "test@example.com", 
        "password": "password123",
        "role": "user"
    }
    
    try:
        response = requests.post(
            "http://127.0.0.1:5000/api/signup",
            headers={"Content-Type": "application/json"},
            json=data,
            timeout=10
        )
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 201
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_login():
    print("\n🧪 Testing Login...")
    data = {
        "email": "test@example.com",
        "password": "password123"
    }
    
    try:
        response = requests.post(
            "http://127.0.0.1:5000/api/login",
            headers={"Content-Type": "application/json"},
            json=data,
            timeout=10
        )
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Testing Auth Endpoints")
    print("=" * 30)
    
    signup_ok = test_signup()
    login_ok = test_login()
    
    print("\n" + "=" * 30)
    print(f"Signup: {'✅ PASS' if signup_ok else '❌ FAIL'}")
    print(f"Login: {'✅ PASS' if login_ok else '❌ FAIL'}")