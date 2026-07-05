import jwt
import datetime
from functools import wraps
from flask import request, jsonify, current_app
from backend.models import User

def generate_token(user_id, role):
    """Generates a secure JWT token for a user session."""
    try:
        payload = {
            'exp': datetime.datetime.utcnow() + current_app.config['JWT_ACCESS_TOKEN_EXPIRES'],
            'iat': datetime.datetime.utcnow(),
            'sub': user_id,
            'role': role
        }
        return jwt.encode(
            payload,
            current_app.config['JWT_SECRET_KEY'],
            algorithm='HS256'
        )
    except Exception as e:
        return str(e)

def decode_token(token):
    """Decodes a JWT token and returns user ID and role if valid."""
    try:
        payload = jwt.decode(
            token,
            current_app.config['JWT_SECRET_KEY'],
            algorithms=['HS256']
        )
        return {
            'success': True,
            'user_id': payload['sub'],
            'role': payload['role']
        }
    except jwt.ExpiredSignatureError:
        return {'success': False, 'message': 'Token has expired. Please log in again.'}
    except jwt.InvalidTokenError:
        return {'success': False, 'message': 'Invalid token. Please authenticate.'}

def token_required(f):
    """Decorator to require valid JWT authentication for routes."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Check authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Expecting format: Bearer <token>
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({'message': 'Authorization header format must be Bearer <token>'}), 401
                
        if not token:
            return jsonify({'message': 'Authentication token is missing!'}), 401
            
        result = decode_token(token)
        if not result['success']:
            return jsonify({'message': result['message']}), 401
            
        current_user = User.query.get(result['user_id'])
        if not current_user:
            return jsonify({'message': 'User not found!'}), 401
            
        if current_user.status == 'blocked':
            return jsonify({'message': 'Your account has been blocked by the Administrator.'}), 403
            
        return f(current_user, *args, **kwargs)
        
    return decorated

def admin_required(f):
    """Decorator to require Administrator privileges for routes."""
    @wraps(f)
    def decorated(current_user, *args, **kwargs):
        if current_user.role != 'admin':
            return jsonify({'message': 'Access denied: Administrator privileges required.'}), 403
        return f(current_user, *args, **kwargs)
    return decorated
