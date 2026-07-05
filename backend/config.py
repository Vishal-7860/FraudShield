import os
from datetime import timedelta

class Config:
    # Flask Security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-dev-key-change-in-production')
    
    # JWT Authentication Config
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-session-token-key-12345')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # Database Config
    # If DATABASE_URL is set (e.g. on Render), format it for SQLAlchemy (MySQL or Postgres)
    # Default to SQLite local database for instant, zero-config local testing
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 
        'sqlite:///fraud_detection.db'
    )
    # Ensure MySQL compatibility if URL starts with mysql://
    if SQLALCHEMY_DATABASE_URI.startswith('mysql://'):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace('mysql://', 'mysql+pymysql://')
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Geolocation Config
    GEOLOCATION_API_URL = "http://ip-api.com/json"
    
    # Email Alerts Config (Brevo / SMTP)
    SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp-relay.brevo.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USER = os.environ.get('SMTP_USER', '')  # Brevo SMTP login
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')  # Brevo SMTP master password
    FROM_EMAIL = os.environ.get('FROM_EMAIL', 'security@fraudshield.bank')
    
    # CORS Config
    CORS_HEADERS = 'Content-Type'
