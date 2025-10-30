#!/usr/bin/env python3
"""Test chat functionality for EVANA"""

import requests
import json

API_BASE = "http://127.0.0.1:5000/api"

def test_chat():
    """Test the chat endpoint"""
    print("🧪 Testing EVANA Chat...")
    
    # Test data
    chat_data = {
        "message": "Hello EVANA, how are you today?",
        "user_id": 1  # Assuming user ID 1 exists
    }
    
    try:
        response = requests.post(
            f"{API_BASE}/chat/openai",
            headers={"Content-Type": "application/json"},
            json=chat_data,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Chat test successful!")
            print(f"🤖 EVANA replied: {data.get('reply', 'No reply')}")
            print(f"🔧 Powered by: {data.get('powered_by', 'unknown')}")
            return True
        else:
            print(f"❌ Chat test failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Chat test error: {e}")
        return False

def test_health():
    """Test the health endpoint"""
    print("🧪 Testing Health Endpoint...")
    
    try:
        response = requests.get(f"{API_BASE}/health", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Health check passed!")
            print(f"📊 Stats: {data.get('stats', {})}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 EVANA API Test Suite")
    print("=" * 40)
    
    health_ok = test_health()
    print()
    
    if health_ok:
        chat_ok = test_chat()
        
        if chat_ok:
            print("\n🎉 All API tests passed! Your EVANA project is fully working!")
            print("\n📝 Next steps:")
            print("1. Open your browser and go to: http://127.0.0.1:5000")
            print("2. Create an account or login")
            print("3. Start chatting with EVANA!")
        else:
            print("\n⚠️ Chat functionality has issues, but basic API works.")
    else:
        print("\n❌ Basic API is not working. Check the server logs.")