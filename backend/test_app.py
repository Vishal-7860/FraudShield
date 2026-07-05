import os
# Force SQLAlchemy to use an isolated in-memory SQLite database before backend initialization
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'

import unittest
import json
import tempfile
from backend.app import app, db
from backend.models import User, Transaction, FraudAlert

class FraudShieldTestCase(unittest.TestCase):
    def setUp(self):
        """Sets up a clean database and application state before each test."""
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        
        self.app = app.test_client()
        
        with app.app_context():
            # Drop and recreate all tables to guarantee perfect isolation
            db.drop_all()
            db.create_all()
            
            # Seed a default admin and users for testing
            admin = User(username='test_admin', email='test_admin@test.com', role='admin')
            admin.set_password('adminpass')
            
            user = User(username='test_user', email='test_user@test.com', role='user', balance=50000.00)
            user.set_password('userpass')
            
            recipient = User(username='test_recipient', email='recipient@test.com', role='user', balance=1000.00)
            recipient.set_password('userpass')
            
            db.session.add_all([admin, user, recipient])
            db.session.commit()

    def tearDown(self):
        """Cleans up the database after each test."""
        with app.app_context():
            db.session.remove()
            db.drop_all()

    # --- Authentication Tests ---

    def test_user_registration(self):
        """Tests that a new user registration succeeds."""
        payload = {
            'username': 'new_user',
            'email': 'new_user@example.com',
            'password': 'securepassword123',
            'full_name': 'New User',
            'phone': '+11223344',
            'address': '789 Oak Ave'
        }
        response = self.app.post('/api/auth/register',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 201)
        self.assertIn('registered successfully', data['message'])

    def test_duplicate_registration_fail(self):
        """Tests that duplicate registrations fail gracefully."""
        payload = {
            'username': 'test_user',
            'email': 'different_email@test.com',
            'password': 'somepassword'
        }
        response = self.app.post('/api/auth/register',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('taken', data['message'])

    def test_login_success(self):
        """Tests that authenticating with correct credentials returns a JWT token."""
        payload = {
            'identifier': 'test_user',
            'password': 'userpass'
        }
        response = self.app.post('/api/auth/login',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', data)
        self.assertEqual(data['user']['username'], 'test_user')

    def test_login_invalid_password(self):
        """Tests that logging in with incorrect password fails."""
        payload = {
            'identifier': 'test_user',
            'password': 'wrongpassword'
        }
        response = self.app.post('/api/auth/login',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 401)
        self.assertIn('Invalid credentials', data['message'])

    # --- Transaction & AI Monitoring Tests ---

    def test_genuine_transaction(self):
        """Tests that a typical transfer is marked as genuine."""
        # 1. Login to get token
        login_res = self.app.post('/api/auth/login',
                                  data=json.dumps({'identifier': 'test_user', 'password': 'userpass'}),
                                  content_type='application/json')
        token = json.loads(login_res.data)['token']
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        
        # 2. Run small transfer transaction
        payload = {
            'amount': 150.00,
            'type': 'transfer',
            'receiver': 'test_recipient',
            'device_type': 'Desktop',
            'ip_address': '12.34.56.78'
        }
        response = self.app.post('/api/user/transaction',
                                 data=json.dumps(payload),
                                 headers=headers)
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 201)
        self.assertFalse(data['flagged'])
        self.assertEqual(data['transaction']['fraud_prediction'], 'Genuine')
        self.assertEqual(data['transaction']['risk_level'], 'Low')

    def test_fraudulent_transaction_detection(self):
        """Tests that a highly anomalous transaction is flagged as fraud."""
        # 1. Login to get token
        login_res = self.app.post('/api/auth/login',
                                  data=json.dumps({'identifier': 'test_user', 'password': 'userpass'}),
                                  content_type='application/json')
        token = json.loads(login_res.data)['token']
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        
        # 2. Submit high risk transfer: Very high amount triggers fallback heuristics & model
        payload = {
            'amount': 9500.00,
            'type': 'transfer',
            'receiver': 'test_recipient',
            'device_type': 'Mobile',
            'ip_address': '203.0.113.88' # Dummy IP for simulation
        }
        response = self.app.post('/api/user/transaction',
                                 data=json.dumps(payload),
                                 headers=headers)
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 201)
        self.assertTrue(data['flagged'])
        self.assertEqual(data['transaction']['fraud_prediction'], 'Fraud')
        self.assertEqual(data['transaction']['risk_level'], 'High')
        self.assertTrue(len(data['transaction']['reason']) > 0)

if __name__ == '__main__':
    unittest.main()
