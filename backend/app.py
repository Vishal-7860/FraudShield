import os
import datetime
import random
import pickle
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
from backend.config import Config
from backend.models import db, User, UserProfile, Transaction, FraudAlert
from backend.auth import token_required, admin_required, generate_token
from backend.email_alert import send_fraud_email_alert
import requests

app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS for frontend integration
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize database
db.init_app(app)

# Load AI Model and Scaler
model = None
scaler = None

model_path = os.path.join(os.path.dirname(__file__), 'ai', 'fraud_model.pkl')
scaler_path = os.path.join(os.path.dirname(__file__), 'ai', 'scaler.pkl')

try:
    if os.path.exists(model_path) and os.path.exists(scaler_path):
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
        print("AI Fraud Model and Scaler loaded successfully.")
    else:
        print("WARNING: AI model files not found. Run 'python backend/ai/train_model.py' to train. Using heuristics fallback.")
except Exception as e:
    print(f"WARNING: Failed to load AI Model: {e}. Using heuristics fallback.")


def get_ip_geolocation(ip):
    """Fetches location from ip-api.com. Falls back to mock values for local IPs."""
    if ip in ['127.0.0.1', 'localhost', '::1'] or ip.startswith('192.168.') or ip.startswith('10.'):
        mock_locations = [
            "New York, United States",
            "London, United Kingdom",
            "Toronto, Canada",
            "Sydney, Australia",
            "Paris, France",
            "Tokyo, Japan",
            "Berlin, Germany"
        ]
        return random.choice(mock_locations)
    try:
        response = requests.get(f"{Config.GEOLOCATION_API_URL}/{ip}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                return f"{data.get('city')}, {data.get('country')}"
    except Exception as e:
        print(f"Geolocation API error: {e}")
    return "Unknown Location"


def predict_fraud(amount, transaction_type_str, device_type_str, is_new_location, ip_address):
    """
    Predicts fraud probability and risk metrics.
    Uses Random Forest if loaded; otherwise, falls back to high-fidelity heuristics.
    """
    # Mapping strings to numerical categories matching training data
    # 0: Transfer, 1: Deposit, 2: Withdrawal
    tx_type_map = {'transfer': 0, 'deposit': 1, 'withdrawal': 2}
    tx_type_code = tx_type_map.get(transaction_type_str.lower(), 0)
    
    # 0: Desktop, 1: Mobile, 2: Tablet
    device_map = {'desktop': 0, 'mobile': 1, 'tablet': 2}
    device_code = device_map.get(device_type_str.lower(), 0)
    
    # Extract current hour of day
    hour_of_day = datetime.datetime.utcnow().hour
    
    # Simple simulated reputation risk score (randomized based on IP address)
    # If IP address ends in a prime number or odd number, vary the reputation score
    random.seed(sum(map(ord, ip_address)))
    risk_score = random.uniform(10, 85)
    
    # If the amount is extremely high, raise risk score
    if amount > 5000:
        risk_score += 15
    risk_score = min(risk_score, 100)
    
    reasons = []
    
    if model is not None and scaler is not None:
        # Prepare input features vector
        features = np.array([[
            amount, 
            hour_of_day, 
            tx_type_code, 
            device_code, 
            1 if is_new_location else 0, 
            risk_score
        ]])
        
        # Scale features
        features_scaled = scaler.transform(features)
        
        # Run prediction
        prob = model.predict_proba(features_scaled)[0][1] * 100 # % probability
        prediction_class = model.predict(features_scaled)[0]
        prediction_str = "Fraud" if prediction_class == 1 else "Genuine"
        
        # Extract reasons based on feature thresholds
        if amount > 4000:
            reasons.append("Unusually high transaction amount.")
        if hour_of_day in [1, 2, 3, 4] and tx_type_code in [0, 2]:
            reasons.append("Transfer/withdrawal request executed during suspicious late night hours (1AM-5AM UTC).")
        if is_new_location:
            reasons.append("Access request initiated from a newly registered geographical location.")
        if risk_score > 70:
            reasons.append("IP address reputation risk score is elevated.")
        if device_code == 1 and amount > 2000:
            reasons.append("Large volume mobile transfer.")
            
        if not reasons:
            if prediction_str == "Fraud":
                reasons.append("Algorithmic flags raised based on multi-factor pattern variance.")
            else:
                reasons.append("Transaction characteristics align with regular client profiles.")
    else:
        # Heuristics Fallback Engine
        prob = 2.0  # Base probability
        if amount > 8000:
            prob += 80.0
            reasons.append("Unusually high transaction amount.")
        elif amount > 4000:
            prob += 50.0
            reasons.append("High transaction amount.")
        elif amount > 1500:
            prob += 20.0
            
        if hour_of_day in [1, 2, 3, 4] and transaction_type_str.lower() in ['transfer', 'withdrawal']:
            prob += 20.0
            reasons.append("Transfer/withdrawal request executed during suspicious late night hours (1AM-5AM UTC).")
            if is_new_location:
                prob += 20.0
                reasons.append("Access request initiated from a newly registered geographical location.")
        elif is_new_location:
            prob += 10.0
            reasons.append("Access request initiated from a newly registered geographical location.")
            
        if risk_score > 75:
            prob += 30.0
            reasons.append("IP address reputation risk score is elevated.")
            
        prob = min(prob, 99.9)
        prediction_str = "Fraud" if prob >= 50.0 else "Genuine"
        
        if not reasons:
            reasons.append("Transaction characteristics align with regular client profiles.")
            
    # Risk Level Determination
    if prob < 30.0:
        risk_level = "Low"
    elif prob < 70.0:
        risk_level = "Medium"
    else:
        risk_level = "High"
        
    reason_str = "; ".join(reasons)
    
    return {
        'probability': round(prob, 2),
        'prediction': prediction_str,
        'risk_level': risk_level,
        'risk_score': round(risk_score, 2),
        'reason': reason_str
    }


def seed_database():
    """Initializes schema and seeds standard admin and testing accounts."""
    db.create_all()
    
    # Check if admin user already exists
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        print("Initial launch: Seeding admin and test accounts...")
        # Create Admin
        admin = User(
            username='admin',
            email='admin@fraudshield.com',
            role='admin',
            status='active',
            balance=1000000.00
        )
        admin.set_password('adminpassword')
        db.session.add(admin)
        
        # Create Demo User 1
        user1 = User(
            username='johndoe',
            email='john.doe@gmail.com',
            role='user',
            status='active',
            balance=5000.00
        )
        user1.set_password('password123')
        db.session.add(user1)
        
        # Create Demo User 2 (for transfers)
        user2 = User(
            username='janedoe',
            email='jane.doe@gmail.com',
            role='user',
            status='active',
            balance=2500.00
        )
        user2.set_password('password123')
        db.session.add(user2)
        
        db.session.commit()
        
        # Create user profiles
        profile_admin = UserProfile(user_id=admin.id, full_name='System Administrator', phone='+1234567890', address='Security Operations Center')
        profile_user1 = UserProfile(user_id=user1.id, full_name='John Doe', phone='+1987654321', address='102 Wall Street, New York, NY')
        profile_user2 = UserProfile(user_id=user2.id, full_name='Jane Doe', phone='+1555123456', address='450 Sunset Blvd, Los Angeles, CA')
        
        db.session.add_all([profile_admin, profile_user1, profile_user2])
        
        # Seed a few demo transactions to make the dashboards visually rich from start
        tx_data = [
            {"amount": 100.00, "sender": user1, "receiver": user2, "type": "transfer", "device": "Desktop", "ip": "12.34.56.78", "loc": "New York, United States", "is_fraud": False},
            {"amount": 2500.00, "sender": user2, "receiver": user1, "type": "transfer", "device": "Mobile", "ip": "87.65.43.21", "loc": "Los Angeles, United States", "is_fraud": False},
            {"amount": 800.00, "sender": None, "receiver": user1, "type": "deposit", "device": "Desktop", "ip": "127.0.0.1", "loc": "New York, United States", "is_fraud": False},
            # A flagged fraudulent transaction
            {"amount": 8500.00, "sender": user1, "receiver": user2, "type": "transfer", "device": "Mobile", "ip": "198.51.100.42", "loc": "Moscow, Russia", "is_fraud": True}
        ]
        
        for tx in tx_data:
            sender_id = tx["sender"].id if tx["sender"] else None
            receiver_id = tx["receiver"].id if tx["receiver"] else None
            sender_name = tx["sender"].username if tx["sender"] else "External Deposit"
            receiver_name = tx["receiver"].username if tx["receiver"] else "External Withdrawal"
            
            # Predict metrics
            res = predict_fraud(tx["amount"], tx["type"], tx["device"], tx["is_fraud"], tx["ip"])
            # Override prediction for the flagged one to ensure it stays fraud
            if tx["is_fraud"]:
                res["prediction"] = "Fraud"
                res["risk_level"] = "High"
                res["probability"] = 94.5
                res["reason"] = "Transaction amount exceeds usual threshold; Access request initiated from a newly registered geographical location; IP address reputation risk score is elevated."
                
            transaction = Transaction(
                amount=tx["amount"],
                sender_id=sender_id,
                receiver_id=receiver_id,
                sender_name=sender_name,
                receiver_name=receiver_name,
                device_type=tx["device"],
                ip_address=tx["ip"],
                location=tx["loc"],
                transaction_type=tx["type"],
                risk_score=res["risk_score"],
                fraud_probability=res["probability"],
                fraud_prediction=res["prediction"],
                risk_level=res["risk_level"],
                reason=res["reason"]
            )
            db.session.add(transaction)
            db.session.commit()
            
            # If fraud, add an alert
            if res["prediction"] == "Fraud":
                alert = FraudAlert(transaction_id=transaction.id, user_id=user1.id, status='pending')
                db.session.add(alert)
                
                # Apply transaction debit for demo visual logic anyway
                user1.balance = float(user1.balance) - tx["amount"]
                user2.balance = float(user2.balance) + tx["amount"]
                
        db.session.commit()
        print("Database seeded successfully.")


# Create DB tables and seed within app context
with app.app_context():
    seed_database()


# ---------------- API ROUTES ----------------

@app.route('/')
def home():
    return jsonify({
        'name': 'AI Fraud Detection System API',
        'status': 'Running',
        'version': '1.0.0',
        'environment': 'Development' if app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite') else 'Production'
    })


# --- Authentication Endpoints ---

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    full_name = data.get('full_name', '')
    phone = data.get('phone', '')
    address = data.get('address', '')
    
    if not username or not email or not password:
        return jsonify({'message': 'Missing required fields: username, email, and password.'}), 400
        
    if User.query.filter_by(username=username).first():
        return jsonify({'message': 'Username is already taken.'}), 400
        
    if User.query.filter_by(email=email).first():
        return jsonify({'message': 'Email is already registered.'}), 400
        
    try:
        user = User(username=username, email=email, role='user', status='active', balance=1000.00)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        profile = UserProfile(user_id=user.id, full_name=full_name, phone=phone, address=address)
        db.session.add(profile)
        db.session.commit()
        
        return jsonify({'message': 'User registered successfully. Initial balance: $1,000.00.'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Server error: {e}'}), 500


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    identifier = data.get('identifier') # Can be username or email
    password = data.get('password')
    
    if not identifier or not password:
        return jsonify({'message': 'Please enter both credentials.'}), 400
        
    user = User.query.filter((User.username == identifier) | (User.email == identifier)).first()
    
    if not user or not user.check_password(password):
        return jsonify({'message': 'Invalid credentials. Please try again.'}), 401
        
    if user.status == 'blocked':
        return jsonify({'message': 'Access blocked. Please contact customer support.'}), 403
        
    token = generate_token(user.id, user.role)
    
    return jsonify({
        'token': token,
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'balance': float(user.balance)
        }
    }), 200


# --- User Endpoints ---

@app.route('/api/user/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    return jsonify(current_user.to_dict()), 200


@app.route('/api/user/profile', methods=['POST'])
@token_required
def update_profile(current_user):
    data = request.get_json() or {}
    email = data.get('email')
    full_name = data.get('full_name')
    phone = data.get('phone')
    address = data.get('address')
    password = data.get('password')
    
    if email and email != current_user.email:
        # Check if email taken
        if User.query.filter(User.email == email, User.id != current_user.id).first():
            return jsonify({'message': 'Email is already registered.'}), 400
        current_user.email = email
        
    if not current_user.profile:
        current_user.profile = UserProfile(user_id=current_user.id)
        
    if full_name is not None:
        current_user.profile.full_name = full_name
    if phone is not None:
        current_user.profile.phone = phone
    if address is not None:
        current_user.profile.address = address
        
    if password:
        current_user.set_password(password)
        
    try:
        db.session.commit()
        return jsonify({'message': 'Profile updated successfully.', 'user': current_user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Server error: {e}'}), 500


@app.route('/api/user/dashboard', methods=['GET'])
@token_required
def get_user_dashboard(current_user):
    # Fetch recent transactions where this user is sender or receiver
    transactions = Transaction.query.filter(
        (Transaction.sender_id == current_user.id) | (Transaction.receiver_id == current_user.id)
    ).order_by(Transaction.timestamp.desc()).all()
    
    # Fetch active/pending fraud alerts for this user
    alerts = FraudAlert.query.filter_by(user_id=current_user.id).order_by(FraudAlert.created_at.desc()).all()
    
    return jsonify({
        'balance': float(current_user.balance),
        'transactions': [t.to_dict() for t in transactions],
        'alerts': [a.to_dict() for a in alerts]
    }), 200


@app.route('/api/user/transaction', methods=['POST'])
@token_required
def make_transaction(current_user):
    data = request.get_json() or {}
    amount = data.get('amount')
    receiver_username = data.get('receiver')
    tx_type = data.get('type') # 'transfer', 'deposit', 'withdrawal'
    device_type = data.get('device_type', 'Desktop')
    ip_address = data.get('ip_address') or request.remote_addr or '127.0.0.1'
    
    if not amount or float(amount) <= 0:
        return jsonify({'message': 'Invalid transaction amount.'}), 400
        
    amount = float(amount)
    
    # Locate receivers or set default fallbacks
    receiver = None
    sender_name = current_user.username
    receiver_name = ""
    
    if tx_type == 'transfer':
        if not receiver_username:
            return jsonify({'message': 'Recipient username is required.'}), 400
        if receiver_username == current_user.username:
            return jsonify({'message': 'Cannot transfer funds to yourself.'}), 400
            
        receiver = User.query.filter_by(username=receiver_username).first()
        if not receiver:
            return jsonify({'message': 'Recipient user does not exist.'}), 404
            
        if float(current_user.balance) < amount:
            return jsonify({'message': 'Insufficient funds.'}), 400
            
        receiver_name = receiver.username
        
    elif tx_type == 'deposit':
        sender_name = "External Deposit"
        receiver_name = current_user.username
        receiver = current_user
        
    elif tx_type == 'withdrawal':
        if float(current_user.balance) < amount:
            return jsonify({'message': 'Insufficient funds.'}), 400
        sender_name = current_user.username
        receiver_name = "External Withdrawal"
        # sender is current_user, receiver is None
    else:
        return jsonify({'message': 'Invalid transaction type.'}), 400
        
    # Get location
    location = get_ip_geolocation(ip_address)
    
    # Heuristic for is_new_location
    # Check if user has had any previous transaction in this location
    is_new_location = True
    prev_tx = Transaction.query.filter(
        ((Transaction.sender_id == current_user.id) | (Transaction.receiver_id == current_user.id)) & 
        (Transaction.location == location)
    ).first()
    if prev_tx:
        is_new_location = False
        
    # AI Prediction
    prediction = predict_fraud(amount, tx_type, device_type, is_new_location, ip_address)
    
    try:
        # Save transaction log
        transaction = Transaction(
            amount=amount,
            sender_id=current_user.id if tx_type in ['transfer', 'withdrawal'] else None,
            receiver_id=receiver.id if tx_type in ['transfer', 'deposit'] else None,
            sender_name=sender_name,
            receiver_name=receiver_name,
            device_type=device_type,
            ip_address=ip_address,
            location=location,
            transaction_type=tx_type,
            risk_score=prediction['risk_score'],
            fraud_probability=prediction['probability'],
            fraud_prediction=prediction['prediction'],
            risk_level=prediction['risk_level'],
            reason=prediction['reason']
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Action behavior based on prediction
        is_fraud = (prediction['prediction'] == 'Fraud')
        
        if is_fraud:
            # Generate Fraud Alert
            alert = FraudAlert(transaction_id=transaction.id, user_id=current_user.id, status='pending')
            db.session.add(alert)
            
            # Send warning alert
            send_fraud_email_alert(current_user, transaction)
            
            # For demo purposes, we still complete the database transaction ledger, 
            # but label it clearly as Fraud. We can optionally decide to block balances,
            # but updating balance allows showing the transfer occurring and displaying in charts.
            # Let's adjust balances to show the full mock experience
            if tx_type == 'transfer':
                current_user.balance = float(current_user.balance) - amount
                receiver.balance = float(receiver.balance) + amount
            elif tx_type == 'deposit':
                current_user.balance = float(current_user.balance) + amount
            elif tx_type == 'withdrawal':
                current_user.balance = float(current_user.balance) - amount
                
            db.session.commit()
            
            return jsonify({
                'message': 'Transaction flagged as suspicious by AI monitoring. An security alert was generated.',
                'transaction': transaction.to_dict(),
                'flagged': True
            }), 201
            
        else:
            # Process normal genuine transaction
            if tx_type == 'transfer':
                current_user.balance = float(current_user.balance) - amount
                receiver.balance = float(receiver.balance) + amount
            elif tx_type == 'deposit':
                current_user.balance = float(current_user.balance) + amount
            elif tx_type == 'withdrawal':
                current_user.balance = float(current_user.balance) - amount
                
            db.session.commit()
            
            return jsonify({
                'message': 'Transaction processed successfully.',
                'transaction': transaction.to_dict(),
                'flagged': False
            }), 201
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Transaction failed: {e}'}), 500


# --- Admin Endpoints ---

@app.route('/api/admin/dashboard', methods=['GET'])
@token_required
@admin_required
def get_admin_dashboard(current_user):
    # Aggregations
    total_users = User.query.filter_by(role='user').count()
    blocked_users = User.query.filter_by(role='user', status='blocked').count()
    
    all_txs = Transaction.query.all()
    total_tx_count = len(all_txs)
    
    total_volume = sum(float(t.amount) for t in all_txs)
    
    fraud_txs = Transaction.query.filter_by(fraud_prediction='Fraud').all()
    fraud_count = len(fraud_txs)
    fraud_volume = sum(float(t.amount) for t in fraud_txs)
    
    fraud_rate = (fraud_count / total_tx_count * 100) if total_tx_count > 0 else 0
    
    # 1. Transactions over time (recent 7 days)
    # Since it's a seed DB, let's group by Transaction Type
    tx_types = {'transfer': 0, 'deposit': 0, 'withdrawal': 0}
    for t in all_txs:
        t_type = t.transaction_type.lower()
        if t_type in tx_types:
            tx_types[t_type] += 1
            
    # 2. Risk Distribution
    risk_dist = {'Low': 0, 'Medium': 0, 'High': 0}
    for t in all_txs:
        risk = t.risk_level
        if risk in risk_dist:
            risk_dist[risk] += 1
            
    # 3. Device Distribution
    device_dist = {'Desktop': 0, 'Mobile': 0, 'Tablet': 0}
    for t in all_txs:
        dev = t.device_type
        if dev in device_dist:
            device_dist[dev] += 1
            
    # 4. User List details
    users_list = User.query.filter_by(role='user').all()
    
    # 5. Recent Alerts
    alerts = FraudAlert.query.order_by(FraudAlert.created_at.desc()).limit(10).all()
    
    return jsonify({
        'stats': {
            'total_users': total_users,
            'blocked_users': blocked_users,
            'total_transactions': total_tx_count,
            'total_volume': round(total_volume, 2),
            'fraud_count': fraud_count,
            'fraud_volume': round(fraud_volume, 2),
            'fraud_rate': round(fraud_rate, 2)
        },
        'charts': {
            'types': tx_types,
            'risks': risk_dist,
            'devices': device_dist
        },
        'users': [u.to_dict() for u in users_list],
        'alerts': [a.to_dict() for a in alerts]
    }), 200


@app.route('/api/admin/users/<int:user_id>/status', methods=['PUT'])
@token_required
@admin_required
def toggle_user_status(current_user, user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found.'}), 404
        
    data = request.get_json() or {}
    status = data.get('status') # 'active' or 'blocked'
    
    if status not in ['active', 'blocked']:
        return jsonify({'message': 'Invalid status choice.'}), 400
        
    user.status = status
    db.session.commit()
    
    return jsonify({'message': f"User status successfully updated to {status}."}), 200


@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@token_required
@admin_required
def delete_user(current_user, user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found.'}), 404
        
    if user.role == 'admin':
        return jsonify({'message': 'Cannot delete administrator account.'}), 403
        
    try:
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': 'User successfully deleted.'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Server error: {e}'}), 500


@app.route('/api/admin/transactions', methods=['GET'])
@token_required
@admin_required
def get_transactions(current_user):
    tx_type = request.args.get('filter', 'all') # 'all' or 'fraud'
    
    if tx_type == 'fraud':
        txs = Transaction.query.filter_by(fraud_prediction='Fraud').order_by(Transaction.timestamp.desc()).all()
    else:
        txs = Transaction.query.order_by(Transaction.timestamp.desc()).all()
        
    return jsonify([t.to_dict() for t in txs]), 200


@app.route('/api/admin/alerts/<int:alert_id>/status', methods=['PUT'])
@token_required
@admin_required
def update_alert_status(current_user, alert_id):
    alert = FraudAlert.query.get(alert_id)
    if not alert:
        return jsonify({'message': 'Alert not found.'}), 404
        
    data = request.get_json() or {}
    status = data.get('status') # 'resolved' or 'dismissed'
    
    if status not in ['resolved', 'dismissed']:
        return jsonify({'message': 'Invalid alert status choice.'}), 400
        
    alert.status = status
    db.session.commit()
    
    return jsonify({'message': f"Alert status successfully updated to {status}."}), 200


if __name__ == '__main__':
    # Default Flask runs on port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
