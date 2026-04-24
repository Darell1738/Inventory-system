# auth_routes.py
from flask import Blueprint, request, jsonify
from functools import wraps
import jwt
import bcrypt
import datetime
from database import find_user_by_email, users_database, get_next_user_id, find_user_by_id

auth_bp = Blueprint('auth', __name__)

# In production, move this to environment variables!
SECRET_KEY = "your-super-secret-key-change-this-in-production"

def token_required(f):
    """Decorator to protect routes that require authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({"error": "Token is missing"}), 401
        
        try:
            # Remove 'Bearer ' prefix if present
            if token.startswith('Bearer '):
                token = token[7:]
            
            # Decode the token
            data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            current_user = find_user_by_id(data['user_id'])
            
            if not current_user:
                return jsonify({"error": "User not found"}), 401
                
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated

def role_required(allowed_roles):
    """Decorator to check user roles"""
    def decorator(f):
        @wraps(f)
        def decorated(current_user, *args, **kwargs):
            if current_user['role'] not in allowed_roles:
                return jsonify({
                    "error": f"Role '{current_user['role']}' not authorized. Allowed: {allowed_roles}"
                }), 403
            return f(current_user, *args, **kwargs)
        return decorated
    return decorator

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ["firstname", "lastname", "email", "password", "role"]
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing {field}"}), 400
    
    # Check valid roles
    valid_roles = ['admin', 'manager', 'cashier', 'viewer']
    if data['role'].lower() not in valid_roles:
        return jsonify({"error": f"Invalid role. Choose from: {valid_roles}"}), 400
    
    # Check if email already exists
    if find_user_by_email(data["email"]):
        return jsonify({"error": "Email already registered"}), 400
    
    # Hash the password
    hashed_password = bcrypt.hashpw(
        data["password"].encode('utf-8'), 
        bcrypt.gensalt()
    )
    
    # Create new user
    new_user = {
        "id": get_next_user_id(),
        "firstname": data["firstname"],
        "lastname": data["lastname"],
        "email": data["email"],
        "password": hashed_password.decode('utf-8'),
        "role": data["role"].lower(),
        "created_at": datetime.datetime.now().isoformat()
    }
    
    users_database.append(new_user)
    
    return jsonify({
        "message": f"Welcome {new_user['firstname']}! Registered as {new_user['role']}.",
        "user_id": new_user["id"],
        "email": new_user["email"],
        "role": new_user["role"]
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login a user and return JWT token"""
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400
    
    user = find_user_by_email(email)
    
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401
    
    # Check password
    if not bcrypt.checkpw(password.encode('utf-8'), user["password"].encode('utf-8')):
        return jsonify({"error": "Invalid email or password"}), 401
    
    # Generate JWT token
    token = jwt.encode({
        'user_id': user['id'],
        'email': user['email'],
        'role': user['role'],
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }, SECRET_KEY, algorithm='HS256')
    
    return jsonify({
        "message": "Login successful!",
        "access_token": token,
        "token_type": "Bearer",
        "user": {
            "id": user["id"],
            "firstname": user["firstname"],
            "lastname": user["lastname"],
            "email": user["email"],
            "role": user["role"]
        }
    }), 200

@auth_bp.route('/users', methods=['GET'])
@token_required
@role_required(['admin'])
def get_all_users(current_user):
    """Get all users (admin only)"""
    # Don't send passwords back
    safe_users = []
    for user in users_database:
        safe_users.append({
            "id": user["id"],
            "firstname": user["firstname"],
            "lastname": user["lastname"],
            "email": user["email"],
            "role": user["role"],
            "created_at": user.get("created_at")
        })
    return jsonify(safe_users), 200

@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@token_required
def get_user(current_user, user_id):
    """Get specific user (admin or the user themselves)"""
    if current_user['role'] != 'admin' and current_user['id'] != user_id:
        return jsonify({"error": "Access denied"}), 403
    
    user = find_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    # Don't send password
    safe_user = {
        "id": user["id"],
        "firstname": user["firstname"],
        "lastname": user["lastname"],
        "email": user["email"],
        "role": user["role"],
        "created_at": user.get("created_at")
    }
    return jsonify(safe_user), 200

@auth_bp.route('/verify', methods=['GET'])
@token_required
def verify_token(current_user):
    """Verify if token is valid"""
    return jsonify({
        "valid": True,
        "user": {
            "id": current_user["id"],
            "email": current_user["email"],
            "role": current_user["role"]
        }
    }), 200