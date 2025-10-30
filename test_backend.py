#!/usr/bin/env python3
"""
EVANA Backend Testing Script
Tests all API endpoints and database relationships
"""

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:5000/api"

def test_health_check():
    """Test health check endpoint"""
    print("🔍 Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['status']}")
            print(f"   Database: {data['database']}")
            print(f"   Stats: {data['stats']}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_user_signup_login():
    """Test user signup and login"""
    print("\n🔍 Testing user signup and login...")
    
    # Test signup
    signup_data = {
        "name": "Test User",
        "email": "testuser@example.com",
        "password": "password123",
        "role": "user"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/signup", json=signup_data)
        if response.status_code in [201, 400]:  # 400 if user already exists
            print("✅ Signup endpoint working")
        else:
            print(f"❌ Signup failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Signup error: {e}")
        return None
    
    # Test login
    login_data = {
        "email": "testuser@example.com",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/login", json=login_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Login successful: {data['name']} (ID: {data['user_id']})")
            return data['user_id']
        else:
            print(f"❌ Login failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Login error: {e}")
        return None

def test_caretaker_signup_login():
    """Test caretaker signup and login"""
    print("\n🔍 Testing caretaker signup and login...")
    
    # Test caretaker signup
    signup_data = {
        "name": "Test Caretaker",
        "email": "caretaker@example.com",
        "password": "password123",
        "role": "caretaker"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/signup", json=signup_data)
        if response.status_code in [201, 400]:  # 400 if user already exists
            print("✅ Caretaker signup endpoint working")
        else:
            print(f"❌ Caretaker signup failed: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Caretaker signup error: {e}")
        return None
    
    # Test caretaker login
    login_data = {
        "email": "caretaker@example.com",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/login", json=login_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Caretaker login successful: {data['name']} (Role: {data['role']})")
            return data['user_id']
        else:
            print(f"❌ Caretaker login failed: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Caretaker login error: {e}")
        return None

def test_reminders_crud(user_id):
    """Test complete CRUD operations for reminders"""
    print(f"\n🔍 Testing reminders CRUD for user {user_id}...")
    
    # CREATE - Add reminder
    reminder_data = {
        "user_id": user_id,
        "label": "Take morning medication",
        "time": "08:00"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/reminders", json=reminder_data)
        if response.status_code == 201:
            data = response.json()
            reminder_id = data['reminder']['id']
            print(f"✅ Reminder created: ID {reminder_id}")
        else:
            print(f"❌ Reminder creation failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Reminder creation error: {e}")
        return False
    
    # READ - Get reminders
    try:
        response = requests.get(f"{BASE_URL}/reminders/{user_id}")
        if response.status_code == 200:
            reminders = response.json()
            print(f"✅ Retrieved {len(reminders)} reminders")
        else:
            print(f"❌ Reminder retrieval failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Reminder retrieval error: {e}")
        return False
    
    # UPDATE - Edit reminder
    update_data = {
        "label": "Take morning pills with water",
        "time": "08:30"
    }
    
    try:
        response = requests.put(f"{BASE_URL}/reminders/{reminder_id}", json=update_data)
        if response.status_code == 200:
            print("✅ Reminder updated successfully")
        else:
            print(f"❌ Reminder update failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Reminder update error: {e}")
        return False
    
    # TOGGLE - Toggle reminder status
    try:
        response = requests.put(f"{BASE_URL}/reminders/{reminder_id}/toggle")
        if response.status_code == 200:
            print("✅ Reminder status toggled successfully")
        else:
            print(f"❌ Reminder toggle failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Reminder toggle error: {e}")
        return False
    
    # DELETE - Delete reminder
    try:
        response = requests.delete(f"{BASE_URL}/reminders/{reminder_id}")
        if response.status_code == 200:
            print("✅ Reminder deleted successfully")
        else:
            print(f"❌ Reminder deletion failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Reminder deletion error: {e}")
        return False
    
    return True

def test_mood_analysis_and_logging(user_id):
    """Test mood analysis and logging"""
    print(f"\n🔍 Testing mood analysis and logging for user {user_id}...")
    
    # Test mood analysis
    mood_texts = [
        "I feel really happy and excited today!",
        "I'm feeling quite sad and lonely",
        "Today was okay, nothing special",
        "I'm very anxious about tomorrow"
    ]
    
    for text in mood_texts:
        try:
            # Test analysis
            response = requests.post(f"{BASE_URL}/analyze_mood", json={"text": text})
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Analyzed: '{text[:30]}...' → {data['mood']} ({data['value']}/10)")
                
                # Test manual mood logging
                mood_data = {
                    "user_id": user_id,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "mood": data['mood'],
                    "activity": text,
                    "value": data['value']
                }
                
                log_response = requests.post(f"{BASE_URL}/moodlog", json=mood_data)
                if log_response.status_code == 201:
                    print(f"✅ Mood logged successfully")
                else:
                    print(f"❌ Mood logging failed: {log_response.status_code}")
                    
            else:
                print(f"❌ Mood analysis failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Mood analysis error: {e}")
            return False
    
    # Test mood retrieval
    try:
        response = requests.get(f"{BASE_URL}/moodlog/{user_id}")
        if response.status_code == 200:
            moods = response.json()
            print(f"✅ Retrieved {len(moods)} mood entries")
        else:
            print(f"❌ Mood retrieval failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Mood retrieval error: {e}")
        return False
    
    return True

def test_conversations(user_id):
    """Test conversation system"""
    print(f"\n🔍 Testing conversations for user {user_id}...")
    
    # Test adding conversations
    conversations = [
        {"user_id": user_id, "sender": "user", "message": "Hello Evana, how are you?"},
        {"user_id": user_id, "sender": "evana", "message": "Hello! I'm doing well, thank you for asking. How are you feeling today?"},
        {"user_id": user_id, "sender": "user", "message": "I'm feeling a bit tired but overall good."}
    ]
    
    for conv in conversations:
        try:
            response = requests.post(f"{BASE_URL}/conversations", json=conv)
            if response.status_code == 201:
                print(f"✅ Conversation saved: {conv['sender']} - {conv['message'][:30]}...")
            else:
                print(f"❌ Conversation save failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Conversation save error: {e}")
            return False
    
    # Test retrieving conversations
    try:
        response = requests.get(f"{BASE_URL}/conversations/{user_id}")
        if response.status_code == 200:
            conversations = response.json()
            print(f"✅ Retrieved {len(conversations)} conversations")
        else:
            print(f"❌ Conversation retrieval failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Conversation retrieval error: {e}")
        return False
    
    return True

def test_user_overview(user_id):
    """Test user overview endpoint"""
    print(f"\n🔍 Testing user overview for user {user_id}...")
    
    try:
        response = requests.get(f"{BASE_URL}/user/{user_id}/overview")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ User overview retrieved for {data['name']}")
            print(f"   Reminders: {data['stats']['total_reminders']}")
            print(f"   Mood entries today: {data['stats']['mood_entries_today']}")
            print(f"   Completion rate: {data['completion_rate']}%")
            return True
        else:
            print(f"❌ User overview failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ User overview error: {e}")
        return False

def test_caretaker_overview(user_id):
    """Test caretaker overview endpoint"""
    print(f"\n🔍 Testing caretaker overview for user {user_id}...")
    
    try:
        response = requests.get(f"{BASE_URL}/caretaker/{user_id}/overview")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Caretaker overview retrieved for {data['user']}")
            print(f"   Reminders: {data['statistics']['total_reminders']}")
            print(f"   Mood entries (week): {data['statistics']['mood_entries_week']}")
            print(f"   Completion rate: {data['statistics']['completion_rate']}%")
            return True
        else:
            print(f"❌ Caretaker overview failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Caretaker overview error: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting EVANA Backend Tests")
    print("=" * 50)
    
    # Test health check
    if not test_health_check():
        print("❌ Health check failed. Stopping tests.")
        return
    
    # Test user authentication
    user_id = test_user_signup_login()
    if not user_id:
        print("❌ User authentication failed. Stopping tests.")
        return
    
    # Test caretaker authentication
    caretaker_id = test_caretaker_signup_login()
    if not caretaker_id:
        print("❌ Caretaker authentication failed. Continuing with user tests only.")
    
    # Test all user features
    tests_passed = 0
    total_tests = 5
    
    if test_reminders_crud(user_id):
        tests_passed += 1
    
    if test_mood_analysis_and_logging(user_id):
        tests_passed += 1
    
    if test_conversations(user_id):
        tests_passed += 1
    
    if test_user_overview(user_id):
        tests_passed += 1
    
    if test_caretaker_overview(user_id):
        tests_passed += 1
    
    # Final results
    print("\n" + "=" * 50)
    print(f"🎯 Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! Backend is fully functional.")
    else:
        print(f"⚠️  {total_tests - tests_passed} tests failed. Check the logs above.")
    
    print("=" * 50)

if __name__ == "__main__":
    main()