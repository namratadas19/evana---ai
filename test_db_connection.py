#!/usr/bin/env python3
"""Test database connection for EVANA project"""

import os
from dotenv import load_dotenv
import pymysql

# Load environment variables
load_dotenv()

def test_mysql_connection():
    """Test MySQL database connection"""
    try:
        print("🔍 Testing MySQL connection...")
        
        # Get database credentials
        host = os.getenv('MYSQL_HOST', 'localhost')
        user = os.getenv('MYSQL_USER', 'root')
        password = os.getenv('MYSQL_PASSWORD', 'namrata19')
        database = os.getenv('MYSQL_DATABASE', 'evana_db')
        
        print(f"Host: {host}")
        print(f"User: {user}")
        print(f"Database: {database}")
        
        # Test connection
        connection = pymysql.connect(
            host=host,
            user=user,
            password=password,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        print("✅ MySQL connection successful!")
        
        # Check if database exists
        with connection.cursor() as cursor:
            cursor.execute("SHOW DATABASES")
            databases = [db['Database'] for db in cursor.fetchall()]
            
            if database in databases:
                print(f"✅ Database '{database}' exists!")
            else:
                print(f"⚠️ Database '{database}' does not exist. Creating it...")
                cursor.execute(f"CREATE DATABASE {database}")
                print(f"✅ Database '{database}' created!")
        
        connection.close()
        return True
        
    except Exception as e:
        print(f"❌ MySQL connection failed: {e}")
        return False

def test_flask_app():
    """Test Flask app initialization"""
    try:
        print("\n🔍 Testing Flask app initialization...")
        
        from app import app, db, User
        
        with app.app_context():
            # Test database tables creation
            db.create_all()
            print("✅ Database tables created successfully!")
            
            # Test basic query
            user_count = User.query.count()
            print(f"✅ Database query successful. Users: {user_count}")
            
        return True
        
    except Exception as e:
        print(f"❌ Flask app test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 EVANA Database Connection Test")
    print("=" * 40)
    
    mysql_ok = test_mysql_connection()
    
    if mysql_ok:
        flask_ok = test_flask_app()
        
        if flask_ok:
            print("\n🎉 All tests passed! Your EVANA project should work now.")
        else:
            print("\n⚠️ Flask app has issues. Check the error messages above.")
    else:
        print("\n❌ MySQL connection failed. Please check your database setup.")