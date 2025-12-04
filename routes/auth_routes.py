from functools import wraps
from flask import session, redirect, url_for, flash, jsonify, request  # ADD request import
from models import Users

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Login required'}), 401
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        # Verify user exists in database
        user = Users.query.get(session['user_id'])
        if not user:
            session.clear()
            if request.is_json:
                return jsonify({'error': 'User not found'}), 401
            flash('Session expired. Please log in again.', 'warning')
            return redirect(url_for('auth.login'))
            
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:  # Now request is defined
                return jsonify({'error': 'Login required'}), 401
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        user = Users.query.get(session['user_id'])
        if not user:
            session.clear()
            if request.is_json:  # Now request is defined
                return jsonify({'error': 'User not found'}), 401
            flash('Session expired. Please log in again.', 'warning')
            return redirect(url_for('auth.login'))
        
        if user.role != 'admin':
            if request.is_json:  # Now request is defined
                return jsonify({'error': 'Admin access required'}), 403
            flash('Admin access required.', 'danger')
            return redirect(url_for('user.user_dashboard'))
            
        return f(*args, **kwargs)
    return decorated_function