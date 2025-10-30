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

@app.route('/api/database/status', methods=['GET'])
def database_status():
    """Detailed database status"""
    try:
        # Test all table operations
        tables_status = {}
        
        # Test User table
        try:
            User.query.first()
            tables_status['users'] = 'ok'
        except Exception as e:
            tables_status['users'] = f'error: {str(e)}'
            
        # Test Reminder table
        try:
            Reminder.query.first()
            tables_status['reminders'] = 'ok'
        except Exception as e:
            tables_status['reminders'] = f'error: {str(e)}'
            
        # Test MoodLog table
        try:
            MoodLog.query.first()
            tables_status['mood_logs'] = 'ok'
        except Exception as e:
            tables_status['mood_logs'] = f'error: {str(e)}'
            
        # Test Conversation table
        try:
            Conversation.query.first()
            tables_status['conversations'] = 'ok'
        except Exception as e:
            tables_status['conversations'] = f'error: {str(e)}'
        
        return jsonify({
            'database_url': app.config['SQLALCHEMY_DATABASE_URI'].split('@')[1] if '@' in app.config['SQLALCHEMY_DATABASE_URI'] else 'hidden',
            'tables': tables_status,
            'all_tables_ok': all(status == 'ok' for status in tables_status.values())
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'database_accessible': False
        }), 500

# ---------------------------------------------------------------- #
#  ENHANCED AUTHENTICATION ROUTES
# ---------------------------------------------------------------- #
def validate_email(email):
    """Basic email validation"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'$'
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
#  USER PROFILE ROUTES
# ---------------------------------------------------------------- #
@app.route('/api/user/<int:user_id>/profile', methods=['GET'])
def get_user_profile(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
        return jsonify(user.to_dict()), 200
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/user/<int:user_id>/profile', methods=['PUT'])
def update_user_profile(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        # Update allowed fields
        if 'name' in data:
            name = data['name'].strip()
            if len(name) < 2:
                return jsonify({'message': 'Name must be at least 2 characters long'}), 400
            user.name = name
            
        if 'email' in data:
            email = data['email'].strip().lower()
            if not validate_email(email):
                return jsonify({'message': 'Please enter a valid email address'}), 400
            # Check if email is already taken by another user
            existing_user = User.query.filter_by(email=email).first()
            if existing_user and existing_user.id != user_id:
                return jsonify({'message': 'Email address is already in use'}), 400
            user.email = email
            
        db.session.commit()
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  ENHANCED REMINDER MANAGEMENT
# ---------------------------------------------------------------- #
def validate_time_format(time_str):
    """Validate time format HH:MM"""
    import re
    pattern = r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$'$'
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

@app.route('/api/reminders/<int:user_id>/summary', methods=['GET'])
def get_reminders_summary(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        reminders = Reminder.query.filter_by(user_id=user_id).all()
        
        # Categorize reminders
        completed = [r.to_dict() for r in reminders if r.status]
        pending = [r.to_dict() for r in reminders if not r.status]
        
        # Get current time for missed reminders
        from datetime import datetime, time
        current_time = datetime.now().time()
        
        missed = []
        upcoming = []
        
        for reminder in pending:
            reminder_time = datetime.strptime(reminder['time'], '%H:%M').time()
            if reminder_time < current_time:
                missed.append(reminder)
            else:
                upcoming.append(reminder)
        
        return jsonify({
            'total': len(reminders),
            'completed': completed,
            'pending': pending,
            'upcoming': upcoming,
            'missed': missed,
            'completion_rate': (len(completed) / len(reminders) * 100) if reminders else 0
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500


# ---------------------------------------------------------------- #
#  ENHANCED MOOD LOGGING SYSTEM
# ---------------------------------------------------------------- #
@app.route('/api/moodlog/<int:user_id>', methods=['GET'])
def get_user_moodlog(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get optional date range parameters
        days = request.args.get('days', type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = MoodLog.query.filter_by(user_id=user_id)
        
        if days:
            # Get last N days
            from datetime import datetime, timedelta
            start_date = datetime.now().date() - timedelta(days=days)
            query = query.filter(MoodLog.date >= start_date)
        elif start_date and end_date:
            # Get specific date range
            query = query.filter(MoodLog.date.between(start_date, end_date))
            
        moods = query.order_by(MoodLog.date.desc(), MoodLog.created_at.desc()).all()
        return jsonify([mood.to_dict() for mood in moods]), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/moodlog', methods=['POST'])
def add_user_moodlog():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        user_id = data.get('user_id')
        date_str = data.get('date')
        mood = data.get('mood', '').strip()
        activity = data.get('activity', '').strip()
        value = data.get('value')
        
        # Validation
        if not user_id:
            return jsonify({'message': 'User ID is required'}), 400
        if not date_str:
            return jsonify({'message': 'Date is required'}), 400
        if not mood:
            return jsonify({'message': 'Mood is required'}), 400
        if value is None or not isinstance(value, int) or value < 1 or value > 10:
            return jsonify({'message': 'Mood value must be an integer between 1 and 10'}), 400
            
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Parse date
        try:
            from datetime import datetime
            mood_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'message': 'Invalid date format. Use YYYY-MM-DD'}), 400
            
        new_mood = MoodLog(
            user_id=user_id,
            date=mood_date,
            mood=mood,
            activity=activity,
            value=value
        )
        db.session.add(new_mood)
        db.session.commit()
        
        return jsonify({
            'message': 'Mood entry added successfully!',
            'mood_log': new_mood.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/moodlog/<int:user_id>/trends', methods=['GET'])
def get_mood_trends(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get mood data for different periods
        from datetime import datetime, timedelta
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # 7-day trend
        week_moods = MoodLog.query.filter_by(user_id=user_id)\
            .filter(MoodLog.date >= week_ago)\
            .order_by(MoodLog.date).all()
            
        # 30-day trend
        month_moods = MoodLog.query.filter_by(user_id=user_id)\
            .filter(MoodLog.date >= month_ago)\
            .order_by(MoodLog.date).all()
            
        # Calculate averages
        week_avg = sum(m.value for m in week_moods) / len(week_moods) if week_moods else 0
        month_avg = sum(m.value for m in month_moods) / len(month_moods) if month_moods else 0
        
        # Most common moods
        mood_counts = {}
        for mood in month_moods:
            mood_counts[mood.mood] = mood_counts.get(mood.mood, 0) + 1
        most_common_mood = max(mood_counts, key=mood_counts.get) if mood_counts else None
        
        return jsonify({
            'week_trend': [m.to_dict() for m in week_moods],
            'month_trend': [m.to_dict() for m in month_moods],
            'week_average': round(week_avg, 1),
            'month_average': round(month_avg, 1),
            'most_common_mood': most_common_mood,
            'total_entries': len(month_moods)
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500


# ---------------------------------------------------------------- #
#  ENHANCED CONVERSATION SYSTEM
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
        
        query = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())
            
        if recent_only:
            # Get conversations from last 24 hours
            from datetime import datetime, timedelta
            yesterday = datetime.now() - timedelta(days=1)
            query = query.filter(Conversation.timestamp >= yesterday)
            
        if limit:
            query = query.limit(limit)
            
        conversations = query.all()
        
        # Return in chronological order (oldest first for display)
        return jsonify([conv.to_dict() for conv in reversed(conversations)]), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/conversations/recent/<int:user_id>', methods=['GET'])
def get_recent_conversations(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get last 10 recent conversations
        conversations = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(10).all()
            
        return jsonify([conv.to_dict() for conv in reversed(conversations)]), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/conversations/past/<int:user_id>', methods=['GET'])
def get_past_conversations(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get all conversations except recent ones
        from datetime import datetime, timedelta
        yesterday = datetime.now() - timedelta(days=1)
        
        conversations = Conversation.query.filter_by(user_id=user_id)\
            .filter(Conversation.timestamp < yesterday)\
            .order_by(Conversation.timestamp.desc())\
            .all()
            
        return jsonify([conv.to_dict() for conv in conversations]), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/conversations', methods=['POST'])
def add_user_conversation():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400'message': 'No data provided'}), 400
            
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
#  ENHANCED USER OVERVIEW
# ---------------------------------------------------------------- #
@app.route('/api/user/<int:user_id>/overview', methods=['GET'])
def user_overview(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404

        from datetime import datetime, timedelta
        today = datetime.now().date()
        
        # Get today's data
        today_reminders = Reminder.query.filter_by(user_id=user_id).all()
        today_moods = MoodLog.query.filter_by(user_id=user_id, date=today).all()
        
        # Get recent conversations (last 5)
        recent_conversations = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(5).all()
        
        # Calculate completion rate
        completed_reminders = [r for r in today_reminders if r.status]
        completion_rate = (len(completed_reminders) / len(today_reminders) * 100) if today_reminders else 0
        
        # Get mood average for today
        mood_average = sum(m.value for m in today_moods) / len(today_moods) if today_moods else None
        
        return jsonify({
            'user_id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role,
            'today_mood': [m.to_dict() for m in today_moods],
            'mood_average': round(mood_average, 1) if mood_average else None,
            'today_reminders': [r.to_dict() for r in today_reminders],
            'completion_rate': round(completion_rate, 1),
            'recent_conversations': [c.to_dict() for c in reversed(recent_conversations)],
            'stats': {
                'total_reminders': len(today_reminders),
                'completed_reminders': len(completed_reminders),
                'pending_reminders': len(today_reminders) - len(completed_reminders),
                'mood_entries_today': len(today_moods)
            }
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  ENHANCED CARETAKER FEATURES
# ---------------------------------------------------------------- #
@app.route('/api/caretaker/<int:caretaker_id>/overview', methods=['GET'])
def caretaker_user_overview(caretaker_id):
    try:
        caretaker = User.query.get(caretaker_id)
        if not caretaker or caretaker.role != 'caretaker':
            return jsonify({'message': 'Caretaker not found'}), 404

        # Find paired user
        paired_user = None
        if caretaker.paired_with_email:
            paired_user = User.query.filter_by(email=caretaker.paired_with_email).first()
        
        if not paired_user:
            return jsonify({
                'message': 'No paired user found',
                'caretaker': caretaker.to_dict(),
                'paired_user': None
            }), 200

        from datetime import datetime, timedelta
        
        # Get comprehensive data for paired user
        reminders = Reminder.query.filter_by(user_id=paired_user.id).order_by(Reminder.time).all()
        
        # Get mood data for last 7 days
        week_ago = datetime.now().date() - timedelta(days=7)
        recent_moods = MoodLog.query.filter_by(user_id=paired_user.id)\
            .filter(MoodLog.date >= week_ago)\
            .order_by(MoodLog.date).all()
            
        # Get recent conversations
        recent_conversations = Conversation.query.filter_by(user_id=paired_user.id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(10).all()
        
        # Calculate statistics
        completed_reminders = [r for r in reminders if r.status]
        completion_rate = (len(completed_reminders) / len(reminders) * 100) if reminders else 0
        
        mood_average = sum(m.value for m in recent_moods) / len(recent_moods) if recent_moods else None
        
        # Get today's data
        today = datetime.now().date()
        today_moods = [m for m in recent_moods if m.date == today]
        
        return jsonify({
            'caretaker_id': caretaker.id,
            'caretaker': caretaker.name,
            'user_id': paired_user.id,
            'user': paired_user.name,
            'email': paired_user.email,
            'reminders': [r.to_dict() for r in reminders],
            'mood_trend': [m.to_dict() for m in recent_moods],
            'recent_conversations': [c.to_dict() for c in reversed(recent_conversations)],
            'statistics': {
                'total_reminders': len(reminders),
                'completed_reminders': len(completed_reminders),
                'completion_rate': round(completion_rate, 1),
                'mood_entries_week': len(recent_moods),
                'mood_average_week': round(mood_average, 1) if mood_average else None,
                'conversations_count': len(recent_conversations),
                'today_mood_entries': len(today_moods)
            }
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/caretaker/users', methods=['GET'])
def get_caretaker_users():
    """Get all users that a caretaker can manage"""
    try:
        # For now, return all users with role 'user'
        # In a real system, you'd have a relationship table between caretakers and users
        users = User.query.filter_by(role='user').all()
        
        user_summaries = []
        for user in users:
            # Get basic stats for each user
            reminder_count = Reminder.query.filter_by(user_id=user.id).count()
            mood_count = MoodLog.query.filter_by(user_id=user.id).count()
            
            # Get latest mood
            latest_mood = MoodLog.query.filter_by(user_id=user.id)\
                .order_by(MoodLog.created_at.desc()).first()
            
            user_summaries.append({
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'reminder_count': reminder_count,
                'mood_count': mood_count,
                'latest_mood': latest_mood.to_dict() if latest_mood else None,
                'created_at': user.created_at.isoformat() if user.created_at else None
            })
        
        return jsonify({
            'users': user_summaries,
            'total_users': len(user_summaries)
        }), 200
        
    except Exception as e:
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
#  ENHANCED MOOD ANALYSIS WITH AUTO-STORAGE
# ---------------------------------------------------------------- #
@app.route('/api/analyze_mood', methods=['POST'])
def analyze_mood():
    try:
        data = request.get_json() or {}
        text = (data.get('text') or "").strip()
        user_id = data.get('user_id')
        auto_save = data.get('auto_save', False)

        if not text:
            return jsonify({"message": "No text provided", "mood": "neutral", "value": 5}), 400

        # Enhanced mood analysis with more keywords
        positive_words = {
            "happy", "joy", "joyful", "good", "great", "excellent", "wonderful", "amazing", 
            "love", "excited", "calm", "relaxed", "content", "peaceful", "cheerful", 
            "delighted", "pleased", "satisfied", "grateful", "thankful", "blessed",
            "energetic", "motivated", "optimistic", "hopeful", "confident"
        }
        
        negative_words = {
            "sad", "depressed", "unhappy", "angry", "upset", "stressed", "anxious", 
            "worried", "tired", "exhausted", "frustrated", "disappointed", "lonely",
            "scared", "afraid", "nervous", "overwhelmed", "hopeless", "miserable",
            "irritated", "annoyed", "bored", "restless", "uncomfortable", "pain",
            "hurt", "sick", "unwell", "dizzy", "nauseous"
        }
        
        # Intensity modifiers
        intensity_high = {"very", "extremely", "incredibly", "really", "so", "quite", "totally"}
        intensity_low = {"a bit", "slightly", "somewhat", "kind of", "sort of", "little"}
        
        words = text.lower().split()
        
        # Calculate base score
        positive_score = sum(1 for word in words if word in positive_words)
        negative_score = sum(1 for word in words if word in negative_words)
        
        # Apply intensity modifiers
        for i, word in enumerate(words):
            if word in intensity_high and i < len(words) - 1:
                next_word = words[i + 1]
                if next_word in positive_words:
                    positive_score += 1
                elif next_word in negative_words:
                    negative_score += 1
            elif word in intensity_low and i < len(words) - 1:
                next_word = words[i + 1]
                if next_word in positive_words:
                    positive_score -= 0.5
                elif next_word in negative_words:
                    negative_score -= 0.5
        
        # Calculate final score
        final_score = positive_score - negative_score
        
        # Determine mood and value
        if final_score >= 3:
            mood, value = "happy", 9
        elif final_score >= 2:
            mood, value = "excited", 8
        elif final_score >= 1:
            mood, value = "content", 7
        elif final_score > 0:
            mood, value = "calm", 6
        elif final_score == 0:
            mood, value = "neutral", 5
        elif final_score >= -1:
            mood, value = "anxious", 4
        elif final_score >= -2:
            mood, value = "sad", 3
        else:
            mood, value = "depressed", 2
            
        # Auto-save mood log if requested and user_id provided
        mood_log = None
        if auto_save and user_id:
            try:
                user = User.query.get(user_id)
                if user:
                    from datetime import datetime
                    mood_log = MoodLog(
                        user_id=user_id,
                        date=datetime.now().date(),
                        mood=mood,
                        activity=text,
                        value=value
                    )
                    db.session.add(mood_log)
                    db.session.commit()
            except Exception as e:
                # Don't fail the analysis if saving fails
                print(f"Failed to auto-save mood log: {e}")
                db.session.rollback()

        response_data = {
            "mood": mood,
            "value": value,
            "analysis": {
                "positive_score": positive_score,
                "negative_score": negative_score,
                "final_score": final_score,
                "text_length": len(text),
                "word_count": len(words)
            }
        }
        
        if mood_log:
            response_data["saved"] = True
            response_data["mood_log"] = mood_log.to_dict()
        
        return jsonify(response_data), 200
        
    except Exception as e:
        return jsonify({"message": f"Analysis error: {str(e)}", "mood": "neutral", "value": 5}), 500



# ---------------------------------------------------------------- #
#  RUN SERVER
# ---------------------------------------------------------------- #
if __name__ == '__main__':
    app.run(debug=True)
# ---------------------------------------------------------------- #
#  PAIRING SYSTEM ROUTES
# ---------------------------------------------------------------- #
@app.route('/api/user/<int:user_id>/paired', methods=['GET'])
def get_paired_user(user_id):
    """Get the paired user/caretaker for a given user"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        paired_user = None
        if user.paired_with_email:
            paired_user = User.query.filter_by(email=user.paired_with_email).first()
            
        return jsonify({
            'user': user.to_dict(),
            'paired_user': paired_user.to_dict() if paired_user else None,
            'is_paired': paired_user is not None
        }), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/user/<int:user_id>/pair', methods=['POST'])
def pair_users(user_id):
    """Pair a user with another user (caretaker/patient)"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
            
        pairing_email = data.get('pairing_email', '').strip().lower()
        if not pairing_email:
            return jsonify({'message': 'Pairing email is required'}), 400
            
        if not validate_email(pairing_email):
            return jsonify({'message': 'Please enter a valid email address'}), 400
            
        # Find the user to pair with
        paired_user = User.query.filter_by(email=pairing_email).first()
        if not paired_user:
            return jsonify({'message': 'User with this email not found'}), 404
            
        # Check if roles are compatible (user <-> caretaker)
        if user.role == paired_user.role:
            return jsonify({'message': 'Cannot pair users with the same role'}), 400
            
        # Update pairing for both users
        user.paired_with_email = pairing_email
        paired_user.paired_with_email = user.email
        
        db.session.commit()
        
        return jsonify({
            'message': f'Successfully paired {user.name} with {paired_user.name}',
            'user': user.to_dict(),
            'paired_user': paired_user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@app.route('/api/user/<int:user_id>/unpair', methods=['POST'])
def unpair_users(user_id):
    """Remove pairing between users"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        if not user.paired_with_email:
            return jsonify({'message': 'User is not paired with anyone'}), 400
            
        # Find paired user and remove pairing from both
        paired_user = User.query.filter_by(email=user.paired_with_email).first()
        
        user.paired_with_email = None
        if paired_user:
            paired_user.paired_with_email = None
            
        db.session.commit()
        
        return jsonify({
            'message': 'Users successfully unpaired',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Error: {str(e)}'}), 500

# ---------------------------------------------------------------- #
#  GEMINI PRO INTEGRATION
# ---------------------------------------------------------------- #

def create_therapeutic_prompt(user_message, user_context=None):
    """Create a therapeutic prompt for Gemini Pro"""
    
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
                evana_reply = clean_openai_response(evana_reply)
                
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

def clean_openai_response(response):
    """Clean and format OpenAI response"""
    # Remove any unwanted prefixes
    response = re.sub(r'^(EVANA:|Response:|Reply:)\s*', '', response, flags=re.IGNORECASE)
    
    # Ensure response isn't too long
    if len(response) > 500:
        sentences = response.split('. ')
        response = '. '.join(sentences[:3]) + '.'
    
    return response.strip()

def generate_fallback_response(user_message, user_name):
    """Fallback response system when Gemini is not available"""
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

@app.route('/api/chat/context/<int:user_id>', methods=['GET'])
def get_chat_context(user_id):
    """Get conversation context for better OpenAI responses"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'message': 'User not found'}), 404
            
        # Get recent conversations (last 5)
        recent_conversations = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(5).all()
        
        # Get recent mood logs
        recent_moods = MoodLog.query.filter_by(user_id=user_id)\
            .order_by(MoodLog.created_at.desc())\
            .limit(3).all()
        
        # Build context
        context = {
            'user_name': user.name,
            'user_role': user.role,
            'recent_conversations': [
                {
                    'sender': conv.sender,
                    'message': conv.message[:100],  # Truncate for context
                    'timestamp': conv.timestamp.isoformat()
                } for conv in reversed(recent_conversations)
            ],
            'recent_moods': [
                {
                    'mood': mood.mood,
                    'value': mood.value,
                    'date': mood.date.isoformat()
                } for mood in recent_moods
            ]
        }
        
        return jsonify(context), 200
        
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500