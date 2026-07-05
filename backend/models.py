from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user') # 'admin', 'user'
    status = db.Column(db.String(20), nullable=False, default='active') # 'active', 'blocked'
    balance = db.Column(db.Numeric(15, 2), nullable=False, default=1000.00)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    # Relationships
    profile = db.relationship('UserProfile', backref='user', uselist=False, cascade="all, delete-orphan")
    sent_transactions = db.relationship('Transaction', foreign_keys='Transaction.sender_id', backref='sender_user', lazy=True)
    received_transactions = db.relationship('Transaction', foreign_keys='Transaction.receiver_id', backref='receiver_user', lazy=True)
    alerts = db.relationship('FraudAlert', backref='user', lazy=True, cascade="all, delete-orphan")
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
        
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'status': self.status,
            'balance': float(self.balance),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'profile': self.profile.to_dict() if self.profile else None
        }

class UserProfile(db.Model):
    __tablename__ = 'user_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    full_name = db.Column(db.String(100), default=None)
    phone = db.Column(db.String(20), default=None)
    address = db.Column(db.String(255), default=None)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    def to_dict(self):
        return {
            'full_name': self.full_name,
            'phone': self.phone,
            'address': self.address,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    sender_name = db.Column(db.String(80), nullable=False)
    receiver_name = db.Column(db.String(80), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    device_type = db.Column(db.String(50), nullable=False) # 'Desktop', 'Mobile', 'Tablet'
    ip_address = db.Column(db.String(45), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False) # 'transfer', 'deposit', 'withdrawal'
    risk_score = db.Column(db.Float, nullable=False, default=0.0)
    fraud_probability = db.Column(db.Float, nullable=False, default=0.0) # In %
    fraud_prediction = db.Column(db.String(20), nullable=False, default='Genuine') # 'Fraud', 'Genuine'
    risk_level = db.Column(db.String(20), nullable=False, default='Low') # 'Low', 'Medium', 'High'
    reason = db.Column(db.Text, default=None)
    
    def to_dict(self):
        return {
            'id': self.id,
            'amount': float(self.amount),
            'sender_id': self.sender_id,
            'receiver_id': self.receiver_id,
            'sender_name': self.sender_name,
            'receiver_name': self.receiver_name,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'device_type': self.device_type,
            'ip_address': self.ip_address,
            'location': self.location,
            'transaction_type': self.transaction_type,
            'risk_score': self.risk_score,
            'fraud_probability': self.fraud_probability,
            'fraud_prediction': self.fraud_prediction,
            'risk_level': self.risk_level,
            'reason': self.reason
        }

class FraudAlert(db.Model):
    __tablename__ = 'fraud_alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending') # 'pending', 'resolved', 'dismissed'
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    transaction = db.relationship('Transaction', backref='alerts', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'transaction_id': self.transaction_id,
            'user_id': self.user_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'transaction_details': self.transaction.to_dict() if self.transaction else None
        }
