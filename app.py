from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from openai import OpenAI
import os
from dotenv import load_dotenv
import json
import re


# Load environment variables
load_dotenv()

# ---------------------------------------------------------------- #
#  INITIAL SETUP
# ---------------------------------------------------------------- #
app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)

# MySQL Connection
app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{os.getenv("MYSQL_USER", "root")}:{os.getenv("MYSQL_PASSWORD", "namrata19")}@{os.getenv("MYSQL_HOST", "localhost")}/{os.getenv("MYSQL_DATABASE", "evana_db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Configure OpenAI
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
if OPENAI_API_KEY:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    OPENAI_ENABLED = True
    print("✅ OpenAI initialized successfully")
else:
    OPENAI_ENABLED = False
    print("⚠️ OpenAI not configured - using fallback responses")



# ---------------------------------------------------------------- #
#  ENHANCED DATABASE MODELS WITH PROPER RELATIONSHIPS
# ---------------------------------------------------------------- #
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')
    paired_with_email = db.Column(db.String(120), nullable=True)  # Email of paired user/caretaker
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    reminders = db.relationship('Reminder', backref='user', lazy=True, cascade='all, delete-orphan')
    mood_logs = db.relationship('MoodLog', backref='user', lazy=True, cascade='all, delete-orphan')
    conversations = db.relationship('Conversation', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'paired_with_email': self.paired_with_email,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    label = db.Column(db.String(200), nullable=False)
    time = db.Column(db.String(10), nullable=False)  # Format: HH:MM
    status = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'label': self.label,
            'time': self.time,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class MoodLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    mood = db.Column(db.String(50), nullable=False)
    activity = db.Column(db.Text)
    value = db.Column(db.Integer, nullable=False)  # 1-10 scale
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'date': self.date.isoformat() if self.date else None,
            'mood': self.mood,
            'activity': self.activity,
            'value': self.value,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    sender = db.Column(db.String(50), nullable=False)  # 'user', 'caretaker', 'evana'
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'sender': self.sender,
            'message': self.message,
            'time': self.timestamp.strftime('%H:%M %p') if self.timestamp else None,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }


def init_database():
    """Initialize database with proper error handling"""
    try:
        with app.app_context():
            db.create_all()
            print("✅ Database tables created successfully")
            
            # Check if we can connect and query
            user_count = User.query.count()
            print(f"✅ Database connection verified. Users: {user_count}")
            
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise

# Initialize database
init_database()

# ---------------------------------------------------------------- #
#  BASIC ROUTES & HEALTH CHECKS
# ---------------------------------------------------------------- #
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        user_count = User.query.count()
        reminder_count = Reminder.query.count()
        mood_count = MoodLog.query.count()
        conversation_count = Conversation.query.count()
        
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'timestamp': datetime.utcnow().isoformat(),
            'stats': {
                'users': user_count,
                'reminders': reminder_count,
                'mood_logs': mood_count,
                'conversations': conversation_count
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

# ---------------------------------------------------------------- #
#  ENHANCED AUTHENTICATION ROUTES
# ---------------------------------------------------------------- #
def validate_email(email):
    """Basic email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@app.route('/api/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        name = data.get('name', '').strip()
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        role = data.get('role', 'user').strip().lower()
        pairing_email = data.get('pairing_email', '').strip().lower() if data.get('pairing_email') else None

        # Comprehensive validation
        if not name:
            return jsonify({'message': 'Name is required'}), 400
        if len(name) < 2:
            return jsonify({'message': 'Name must be at least 2 characters long'}), 400
        if not email:
            return jsonify({'message': 'Email is required'}), 400
        if not validate_email(email):
            return jsonify({'message': 'Please enter a valid email address'}), 400
        if not password:
            return jsonify({'message': 'Password is required'}), 400
        if len(password) < 6:
            return jsonify({'message': 'Password must be at least 6 characters long'}), 400
        if role not in ['user', 'caretaker']:
            return jsonify({'message': 'Invalid role specified'}), 400

        # Validate pairing email if provided
        if pairing_email and not validate_email(pairing_email):
            return jsonify({'message': 'Please enter a valid pairing email address'}), 400

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            return jsonify({'message': 'Email address is already registered'}), 400

        # If pairing email is provided, check if the paired user exists
        paired_user = None
        if pairing_email:
            paired_user = User.query.filter_by(email=pairing_email).first()
            # Note: We don't require the paired user to exist yet - they might sign up later

        # Create new user
        hashed_pw = generate_password_hash(password)
        new_user = User(
            name=name, 
            email=email, 
            password=hashed_pw, 
            role=role,
            paired_with_email=pairing_email
        )
        db.session.add(new_user)
        
        # If paired user exists, update their pairing too
        if paired_user and not paired_user.paired_with_email:
            paired_user.paired_with_email = email
        
        db.session.commit()
        
        message = 'Account created successfully!'
        if pairing_email:
            if paired_user:
                message += f' You are now connected with {paired_user.name}.'
            else:
                message += f' You will be connected when {pairing_email} creates their account.'
        
        return jsonify({
            'message': message,
            'user': new_user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Server error: {str(e)}'}), 500


@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')

        # Validation
        if not email:
            return jsonify({'message': 'Email is required'}), 400
        if not password:
            return jsonify({'message': 'Password is required'}), 400
        if not validate_email(email):
            return jsonify({'message': 'Please enter a valid email address'}), 400

        # Find user and verify password
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({'message': 'Invalid email or password'}), 401
        if not check_password_hash(user.password, password):
            return jsonify({'message': 'Invalid email or password'}), 401

        return jsonify({
            'message': 'Login successful',
            'user_id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Server error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  ENHANCED CHAT SYSTEM WITH OPENAI
# ---------------------------------------------------------------- #
def create_therapeutic_prompt(user_message, user_context=None):
    """Create a therapeutic prompt for OpenAI"""
    
    base_prompt = """You are EVANA, a compassionate AI companion designed specifically for elderly care and emotional support. You are warm, empathetic, and therapeutic in your responses.

CORE PERSONALITY:
- Speak like a caring, wise friend who genuinely cares
- Use the user's name when you know it
- Be emotionally intelligent and validate feelings
- Offer gentle guidance and support
- Ask thoughtful follow-up questions
- Remember you're talking to an elderly person who may need extra patience and care

THERAPEUTIC APPROACH:
- Always validate emotions first
- Use active listening techniques
- Offer hope and encouragement
- Suggest practical coping strategies when appropriate
- Be mindful of health concerns, medication reminders, and family relationships
- If someone expresses crisis thoughts, gently encourage professional help

RESPONSE STYLE:
- Keep responses conversational and warm (2-4 sentences typically)
- Use gentle, supportive language
- Include appropriate emojis sparingly (💜, 🌿, 🤗, ✨)
- Ask one thoughtful follow-up question when appropriate
- Avoid being overly clinical or robotic

SAFETY:
- If you detect crisis language (suicide, self-harm), respond with immediate care and suggest professional help
- For medical concerns, encourage consulting healthcare providers
- Never provide specific medical advice

"""
    
    if user_context:
        context_info = f"\nUSER CONTEXT: {user_context}\n"
    else:
        context_info = ""
    
    full_prompt = f"{base_prompt}{context_info}\nUser message: {user_message}\n\nRespond as EVANA with warmth and therapeutic care:"
    
    return full_prompt

def generate_fallback_response(user_message, user_name):
    """Fallback response system when OpenAI is not available"""
    text = user_message.lower()
    
    # Crisis detection
    if any(word in text for word in ['suicide', 'kill myself', 'end it all', 'want to die']):
        return f"{user_name}, I'm deeply concerned about what you've shared. Please reach out to a crisis helpline immediately - call 988 for the Suicide & Crisis Lifeline. You don't have to face this alone. 🆘💜"
    
    # Emotional responses
    if any(word in text for word in ['sad', 'down', 'depressed', 'upset']):
        return f"I can hear the sadness in your words, {user_name}. Your feelings are completely valid, and I'm here with you. Sometimes sharing what's troubling us can help lighten the burden. What's been weighing on your heart? 💜"
    
    if any(word in text for word in ['happy', 'good', 'great', 'wonderful']):
        return f"Your joy is absolutely wonderful to hear, {user_name}! It fills my heart with warmth. What's been bringing you this happiness today? I'd love to celebrate this moment with you! 😊✨"
    
    if any(word in text for word in ['anxious', 'worried', 'scared', 'nervous']):
        return f"I can sense the anxiety in your message, {user_name}. Let's take a moment together - can you take three slow, deep breaths with me? You're safe right now, and this feeling will pass. 🌬️💜"
    
    if any(word in text for word in ['lonely', 'alone', 'isolated']):
        return f"Loneliness can feel so heavy, {user_name}, but you're not truly alone. I'm here with you right now. Sometimes reaching out, even in small ways, can help bridge that gap. What would bring you comfort today? 🤗💜"
    
    if any(word in text for word in ['pain', 'hurt', 'ache', 'sick']):
        return f"I'm sorry you're experiencing pain, {user_name}. Have you been able to take your medications as prescribed? It might be worth discussing this with your healthcare provider. Your comfort matters deeply. 🏥💊"
    
    # General supportive response
    return f"Thank you for sharing that with me, {user_name}. I find our conversations so meaningful. You always have something thoughtful to say. What else is on your mind today? 💭💜"

@app.route('/api/chat/openai', methods=['POST'])
def chat_with_openai():
    """Enhanced chat endpoint using OpenAI"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        user_message = data.get('message', '').strip()
        user_id = data.get('user_id')
        user_context = data.get('context', {})
        
        if not user_message:
            return jsonify({'message': 'Message is required'}), 400
            
        # Get user info for personalization
        user_name = "dear friend"
        if user_id:
            user = User.query.get(user_id)
            if user:
                user_name = user.name.split(' ')[0]
                user_context['name'] = user_name
                user_context['role'] = user.role
        
        # Generate response with OpenAI
        if OPENAI_ENABLED:
            try:
                # Create therapeutic prompt
                prompt = create_therapeutic_prompt(user_message, user_context)
                
                # Generate response with OpenAI
                response = openai_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": user_message}
                    ],
                    max_tokens=300,
                    temperature=0.7,
                )
                
                evana_reply = response.choices[0].message.content.strip()
                
                # Clean up the response
                evana_reply = re.sub(r'^(EVANA:|Response:|Reply:)\s*', '', evana_reply, flags=re.IGNORECASE)
                
                # Ensure response isn't too long
                if len(evana_reply) > 500:
                    sentences = evana_reply.split('. ')
                    evana_reply = '. '.join(sentences[:3]) + '.'
                
            except Exception as openai_error:
                print(f"OpenAI error: {openai_error}")
                # Fallback to rule-based response
                evana_reply = generate_fallback_response(user_message, user_name)
                
        else:
            # Use fallback response system
            evana_reply = generate_fallback_response(user_message, user_name)
        
        # Store conversation in database
        if user_id:
            try:
                # Store user message
                user_conv = Conversation(
                    user_id=user_id,
                    sender="user",
                    message=user_message,
                    timestamp=datetime.utcnow()
                )
                db.session.add(user_conv)
                
                # Store EVANA response
                evana_conv = Conversation(
                    user_id=user_id,
                    sender="evana",
                    message=evana_reply,
                    timestamp=datetime.utcnow()
                )
                db.session.add(evana_conv)
                db.session.commit()
                
            except Exception as db_error:
                print(f"Database error: {db_error}")
                db.session.rollback()
        
        return jsonify({
            'reply': evana_reply,
            'powered_by': 'openai' if OPENAI_ENABLED else 'fallback',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({
            'reply': "I'm having a moment of difficulty connecting my thoughts. Could you please try again? I'm here and want to help. 💜",
            'error': str(e)
        }), 500

# ---------------------------------------------------------------- #
#  CONVERSATION ROUTES
# ---------------------------------------------------------------- #
@app.route('/api/conversations/<int:user_id>', methods=['GET'])
def get_user_conversations(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get optional parameters
        limit = request.args.get('limit', type=int)
        recent_only = request.args.get('recent', type=bool, default=False)
        
        query = Conversation.query.filter_by(user_id=user_id).order_by(Conversation.timestamp.desc())
            
        if recent_only:
            # Get conversations from last 24 hours
            from datetime import timedelta
            yesterday = datetime.now() - timedelta(days=1)
            query = query.filter(Conversation.timestamp >= yesterday)
            
        if limit:
            query = query.limit(limit)
            
        conversations = query.all()
        
        # Return in chronological order (oldest first for display)
        return jsonify([conv.to_dict() for conv in reversed(conversations)]), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/conversations', methods=['POST'])
def add_user_conversation():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        user_id = data.get('user_id')
        sender = data.get('sender', '').strip().lower()
        message = data.get('message', '').strip()
        
        # Validation
        if not user_id:
            return jsonify({'message': 'User ID is required'}), 400
        if not sender:
            return jsonify({'message': 'Sender is required'}), 400
        if sender not in ['user', 'caretaker', 'evana']:
            return jsonify({'message': 'Invalid sender. Must be user, caretaker, or evana'}), 400
        if not message:
            return jsonify({'message': 'Message cannot be empty'}), 400
        if len(message) > 1000:
            return jsonify({'message': 'Message too long. Maximum 1000 characters'}), 400
            
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        new_conversation = Conversation(
            user_id=user_id,
            sender=sender,
            message=message,
            timestamp=datetime.utcnow()
        )
        db.session.add(new_conversation)
        db.session.commit()
        
        return jsonify({
            'message': 'Message saved successfully!',
            'conversation': new_conversation.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  ENHANCED REMINDER MANAGEMENT
# ---------------------------------------------------------------- #
def validate_time_format(time_str):
    """Validate time format HH:MM"""
    pattern = r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$'
    return re.match(pattern, time_str) is not None

@app.route('/api/reminders/<int:user_id>', methods=['GET'])
def get_user_reminders(user_id):
    try:
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        reminders = Reminder.query.filter_by(user_id=user_id).order_by(Reminder.time).all()
        return jsonify([reminder.to_dict() for reminder in reminders]), 200
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/reminders', methods=['POST'])
def add_user_reminder():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        user_id = data.get('user_id')
        label = data.get('label', '').strip()
        time = data.get('time', '').strip()
        
        # Validation
        if not user_id:
            return jsonify({'message': 'User ID is required'}), 400
        if not label:
            return jsonify({'message': 'Reminder label is required'}), 400
        if len(label) < 3:
            return jsonify({'message': 'Reminder label must be at least 3 characters long'}), 400
        if not time:
            return jsonify({'message': 'Time is required'}), 400
        if not validate_time_format(time):
            return jsonify({'message': 'Invalid time format. Use HH:MM (24-hour format)'}), 400
            
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        new_reminder = Reminder(
            user_id=user_id,
            label=label,
            time=time
        )
        db.session.add(new_reminder)
        db.session.commit()
        
        return jsonify({
            'message': 'Reminder added successfully!',
            'reminder': new_reminder.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/reminders/<int:reminder_id>/toggle', methods=['PUT'])
def toggle_user_reminder(reminder_id):
    try:
        reminder = Reminder.query.get(reminder_id)
        if not reminder:
            return jsonify({'message': 'Reminder not found'}), 404
            
        reminder.status = not reminder.status
        db.session.commit()
        
        return jsonify({
            'message': 'Reminder status updated successfully!',
            'reminder': reminder.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/reminders/<int:reminder_id>', methods=['PUT'])
def update_reminder(reminder_id):
    try:
        reminder = Reminder.query.get(reminder_id)
        if not reminder:
            return jsonify({'message': 'Reminder not found'}), 404
            
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        # Update fields if provided
        if 'label' in data:
            label = data['label'].strip()
            if not label:
                return jsonify({'message': 'Reminder label cannot be empty'}), 400
            if len(label) < 3:
                return jsonify({'message': 'Reminder label must be at least 3 characters long'}), 400
            reminder.label = label
            
        if 'time' in data:
            time = data['time'].strip()
            if not time:
                return jsonify({'message': 'Time cannot be empty'}), 400
            if not validate_time_format(time):
                return jsonify({'message': 'Invalid time format. Use HH:MM (24-hour format)'}), 400
            reminder.time = time
            
        db.session.commit()
        return jsonify({
            'message': 'Reminder updated successfully!',
            'reminder': reminder.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/reminders/<int:reminder_id>', methods=['DELETE'])
def delete_reminder(reminder_id):
    try:
        reminder = Reminder.query.get(reminder_id)
        if not reminder:
            return jsonify({'message': 'Reminder not found'}), 404
            
        db.session.delete(reminder)
        db.session.commit()
        
        return jsonify({'message': 'Reminder deleted successfully!'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/caretaker/<int:user_id>/reminders', methods=['POST'])
def caretaker_add_reminder(user_id):
    """Allow caretaker to add reminders for a user"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        label = data.get('label', '').strip()
        time = data.get('time', '').strip()
        
        # Validation
        if not label:
            return jsonify({'message': 'Reminder label is required'}), 400
        if len(label) < 3:
            return jsonify({'message': 'Reminder label must be at least 3 characters long'}), 400
        if not time:
            return jsonify({'message': 'Time is required'}), 400
        if not validate_time_format(time):
            return jsonify({'message': 'Invalid time format. Use HH:MM (24-hour format)'}), 400
            
        new_reminder = Reminder(
            user_id=user_id,
            label=label,
            time=time
        )
        db.session.add(new_reminder)
        db.session.commit()
        
        return jsonify({
            'message': 'Reminder added successfully by caretaker!',
            'reminder': new_reminder.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  RUN SERVER
# ---------------------------------------------------------------- #
if __name__ == '__main__':
    app.run(debug=True)