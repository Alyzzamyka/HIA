from functools import wraps
from flask import session, redirect, url_for, flash
from models import Users

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        user = Users.query.get(session['user_id'])
        if not user or user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            # Redirect to user dashboard instead of main dashboard to avoid loops
            return redirect(url_for('user_dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function