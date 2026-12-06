from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="participant")
    meetings = db.relationship("Meeting", backref="organizer", lazy=True)
    assigned_tasks = db.relationship("ActionItem", backref="assignee", lazy=True)

class Meeting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    meeting_date = db.Column(db.Date, nullable=False)
    meeting_time = db.Column(db.Time, nullable=True)
    description = db.Column(db.Text, default="")
    organizer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    minutes = db.relationship("MeetingMinute", backref="meeting", cascade="all, delete-orphan", lazy=True)
    tasks = db.relationship("ActionItem", backref="meeting", cascade="all, delete-orphan", lazy=True)

class Participant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey("meeting.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    __table_args__ = (db.UniqueConstraint("meeting_id", "user_id"),)

class MeetingMinute(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey("meeting.id"), nullable=False)
    notes = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ActionItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey("meeting.id"), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    task_title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, default="")
    deadline = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(20), default="Medium")
    status = db.Column(db.String(30), default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class FollowUp(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("action_item.id"), nullable=False)
    risk_level = db.Column(db.String(30), nullable=False)
    recommendation = db.Column(db.Text, nullable=False)
    checked_at = db.Column(db.DateTime, default=datetime.utcnow)
    task = db.relationship("ActionItem", backref=db.backref("followups", lazy=True))
