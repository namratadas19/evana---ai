# models.py
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Users table (both elderly users and caretakers; role field distinguishes)
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(300), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")  # 'user' or 'caretaker'
    phone = db.Column(db.String(30))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Pairing (links caretakers to users)
class Pairing(db.Model):
    __tablename__ = "pairings"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    caretaker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Reminders table
class Reminder(db.Model):
    __tablename__ = "reminders"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    label = db.Column(db.String(255))
    time = db.Column(db.String(50))   # simple time string for now
    status = db.Column(db.Boolean, default=False)  # acknowledged or not
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Medications table
class Medication(db.Model):
    __tablename__ = "medications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(200))
    dose = db.Column(db.String(100))
    schedule = db.Column(db.String(200))  # e.g., "9:00 AM; 9:00 PM"
    last_taken = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Memories (favorite people)
class Memory(db.Model):
    __tablename__ = "memories"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(150))
    note = db.Column(db.String(500))
    avatar_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Conversations (store summary, not full audio)
class Conversation(db.Model):
    __tablename__ = "conversations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(250))
    summary = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Mood logs (for last 7 days graph)
class MoodLog(db.Model):
    __tablename__ = "mood_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    value = db.Column(db.Integer)  # 0-10 scale
    activity = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Alert logs (emergency help)
class AlertLog(db.Model):
    __tablename__ = "alert_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    caretaker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    type = db.Column(db.String(100))  # 'emergency','inactivity', etc.
    message = db.Column(db.String(500))
    status = db.Column(db.String(50), default="pending")  # pending/resolved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
