"""
MedQuery User Authentication, Registrations & Profiles Routing Controllers
"""

from flask import Blueprint, request, render_template, redirect, url_for, session, jsonify
from database.connection import db
from models.user_model import User
from models.notification_model import Notification

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    GET/POST /login
    Renders login view or performs credential validation.
    """
    if session.get('user_id'):
        return redirect(url_for('index'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['logged_in'] = True
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            return redirect(url_for('index'))
        else:
            error = 'Invalid username or password. (For admin try: admin / admin123)'
            
    return render_template('login.html', error=error)

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    GET/POST /signup
    Registers a new patient or clinician account.
    """
    if session.get('user_id'):
        return redirect(url_for('index'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        phone_number = request.form.get('phone_number')
        role = request.form.get('role', 'patient') # Default to patient, but allow admin selection for testing
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            error = 'Username already exists. Please choose a different one.'
        else:
            try:
                new_user = User(
                    username=username,
                    email=email if email else None,
                    phone_number=phone_number if phone_number else None,
                    role=role
                )
                new_user.set_password(password)
                db.session.add(new_user)
                db.session.commit()
                
                # Autologin
                session['logged_in'] = True
                session['user_id'] = new_user.id
                session['username'] = new_user.username
                session['role'] = new_user.role
                
                # Add welcome notification
                from services.notification_service import NotificationService
                NotificationService.push_in_app_notification(
                    new_user.id,
                    f"Welcome to MedQuery, {username}! Update your profile settings to get clinical safety alerts.",
                    "tip"
                )
                
                return redirect(url_for('index'))
            except Exception as e:
                db.session.rollback()
                error = f"Database creation error: {str(e)}"
                
    return render_template('signup.html', error=error)

@auth_bp.route('/logout')
def logout():
    """
    GET /logout
    Clears the active session and redirects.
    """
    session.clear()
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    """
    GET/POST /profile
    Renders/updates user settings (email, mobile, notifications preferences).
    """
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('auth.login'))
        
    user = User.query.get(user_id)
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))
        
    success_message = None
    error_message = None
    
    if request.method == 'POST':
        email = request.form.get('email')
        phone_number = request.form.get('phone_number')
        
        try:
            user.email = email if email else None
            user.phone_number = phone_number if phone_number else None
            db.session.commit()
            success_message = "Profile settings successfully updated."
        except Exception as e:
            db.session.rollback()
            error_message = f"Error updating settings: {str(e)}"
            
    return render_template('profile.html', user=user, success_message=success_message, error_message=error_message)

@auth_bp.route('/api/notifications', methods=['GET'])
def get_notifications():
    """
    GET /api/notifications
    Fetches in-app alerts for the current logged-in patient.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401
        
    notifications = Notification.query.filter_by(user_id=user_id).order_by(Notification.created_at.desc()).all()
    return jsonify([n.to_dict() for n in notifications]), 200

@auth_bp.route('/api/notifications/read', methods=['POST'])
def mark_read():
    """
    POST /api/notifications/read
    Marks all user notifications as read.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401
        
    try:
        Notification.query.filter_by(user_id=user_id, is_read=False).update({Notification.is_read: True})
        db.session.commit()
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
