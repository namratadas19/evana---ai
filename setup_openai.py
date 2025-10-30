#!/usr/bin/env python3
"""
EVANA OpenAI Setup Script
This script helps you set up OpenAI integration for EVANA.
"""

import os
import subprocess
import sys

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Packages installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install packages: {e}")
        return False

def setup_env_file():
    """Set up environment file with OpenAI API key"""
    print("\n🔑 Setting up OpenAI API key...")
    
    # Check if .env already exists
    if os.path.exists('.env'):
        print("📄 .env file already exists")
        with open('.env', 'r') as f:
            content = f.read()
            if 'OPENAI_API_KEY=' in content and 'sk-' in content:
                print("✅ OpenAI API key appears to be configured")
                return True
    
    # Get API key from user
    api_key = input("\n🔑 Please enter your OpenAI API key (starts with sk-): ").strip()
    
    if not api_key:
        print("❌ No API key provided")
        return False
    
    if not api_key.startswith('sk-'):
        print("❌ Invalid OpenAI API key format. Should start with 'sk-'")
        return False
    
    # Update .env file
    try:
        if os.path.exists('.env'):
            with open('.env', 'r') as f:
                content = f.read()
            
            # Replace existing OpenAI key or add new one
            if 'OPENAI_API_KEY=' in content:
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('OPENAI_API_KEY='):
                        lines[i] = f'OPENAI_API_KEY={api_key}'
                        break
                content = '\n'.join(lines)
            else:
                content += f'\nOPENAI_API_KEY={api_key}\n'
        else:
            content = f"""# OpenAI API key
OPENAI_API_KEY={api_key}

# Database Configuration
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=namrata19
MYSQL_DATABASE=evana_db
"""
        
        with open('.env', 'w') as f:
            f.write(content)
        
        print("✅ OpenAI API key configured successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Failed to update .env file: {e}")
        return False

def test_openai_connection():
    """Test OpenAI connection"""
    print("\n🧪 Testing OpenAI connection...")
    
    try:
        from openai import OpenAI
        from dotenv import load_dotenv
        
        load_dotenv()
        api_key = os.getenv('OPENAI_API_KEY')
        
        if not api_key or not api_key.startswith('sk-'):
            print("❌ OpenAI API key not configured properly")
            return False
        
        client = OpenAI(api_key=api_key)
        
        # Test with a simple prompt
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": "Hello, this is a test message. Please respond briefly."}
            ],
            max_tokens=50
        )
        
        if response.choices[0].message.content:
            print("✅ OpenAI connection successful!")
            print(f"📝 Test response: {response.choices[0].message.content[:100]}...")
            return True
        else:
            print("❌ OpenAI returned empty response")
            return False
            
    except Exception as e:
        print(f"❌ OpenAI connection failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🤖 EVANA OpenAI Setup")
    print("=" * 40)
    
    # Step 1: Install requirements
    if not install_requirements():
        print("\n❌ Setup failed at package installation")
        return
    
    # Step 2: Setup environment
    if not setup_env_file():
        print("\n❌ Setup failed at API key configuration")
        print("\n📝 Manual setup instructions:")
        print("1. Get your OpenAI API key from: https://platform.openai.com/api-keys")
        print("2. Edit the .env file and add: OPENAI_API_KEY=your_actual_api_key")
        print("3. Run this script again to test the connection")
        return
    
    # Step 3: Test connection
    if test_openai_connection():
        print("\n🎉 EVANA OpenAI setup completed successfully!")
        print("\n🚀 Next steps:")
        print("1. Run: python app.py")
        print("2. Open: http://127.0.0.1:5000")
        print("3. Try the enhanced AI chat with OpenAI!")
    else:
        print("\n❌ Setup completed but OpenAI connection failed")
        print("Please check your API key and try again")

if __name__ == "__main__":
    main()