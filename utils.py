from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped_view

def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if 'role' not in session:
                flash('Please log in first.', 'warning')
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Unauthorized.', 'danger')
                r = session.get('role')
                if r == 'admin':
                    return redirect(url_for('admin_dashboard'))
                if r == 'teacher':
                    return redirect(url_for('teacher_dashboard'))
                if r == 'student':
                    return redirect(url_for('student_dashboard'))
                return redirect(url_for('login'))
            return view(*args, **kwargs)
        return wrapped_view
    return decorator

