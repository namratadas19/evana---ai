#!/usr/bin/env python3
"""
Test script for OpenAI chat functionality in EVANA
"""

import requests
import json

API_BASE = "http://127.0.0.1:5000/api"

def test_openai_chat():
    """Test the OpenAI chat endpoint"""
    print("🧪 Testing OpenAI Chat Integration...")
    
    # Test data
    test_message = {
        "message": "Hello EVANA, I'm feeling a bit anxious today. Can you help me?",
        "user_id": 1
    }
    
    try:
        # Send chat request
        response = requests.post(
            f"{API_BASE}/chat/openai",
            headers={"Content-Type": "application/json"},
            json=test_message,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ OpenAI Chat Test PASSED")
            print(f"📝 User Message: {test_message['message']}")
            print(f"🤖 EVANA Reply: {data.get('reply', 'No reply received')}")
            print(f"⚡ Powered by: {data.get('powered_by', 'Unknown')}")
            return True
        else:
            print(f"❌ Chat test failed with status {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_health_check():
    """Test the health check endpoint"""
    print("\n🏥 Testing Health Check...")
    
    try:
        response = requests.get(f"{API_BASE}/health", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Health Check PASSED")
            print(f"📊 Database Status: {data.get('database', 'Unknown')}")
            print(f"👥 Total Users: {data.get('stats', {}).get('users', 0)}")
            return True
        else:
            print(f"❌ Health check failed with status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 EVANA OpenAI Integration Test Suite")
    print("=" * 50)
    
    # Run tests
    health_ok = test_health_check()
    chat_ok = test_openai_chat()
    
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY:")
    print(f"Health Check: {'✅ PASS' if health_ok else '❌ FAIL'}")
    print(f"OpenAI Chat: {'✅ PASS' if chat_ok else '❌ FAIL'}")
    
    if health_ok and chat_ok:
        print("\n🎉 ALL TESTS PASSED! OpenAI integration is working perfectly!")
    else:
        print("\n⚠️ Some tests failed. Please check the server logs.")