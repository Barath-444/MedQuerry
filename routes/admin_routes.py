"""
MedQuery Administrative & Monitoring Route Controllers
"""

from flask import Blueprint, render_template, session, redirect, url_for, jsonify, request
from database.connection import db
from models.user_model import User
from models.query_model import QueryLog
from models.drug_model import DrugInteraction
from models.notification_model import Notification
from services.notification_service import NotificationService

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
def require_admin():
    """
    Blocks non-admin accounts from loading endpoints in this blueprint.
    """
    if not session.get('logged_in'):
        return redirect(url_for('auth.login'))
    if session.get('role') != 'admin':
        return "Access Forbidden: Administrator role is required.", 403

@admin_bp.route('/admin', methods=['GET'])
def admin_panel():
    """
    GET /admin
    Renders the clinical monitoring console dashboard.
    """
    total_users = User.query.count()
    total_logs = QueryLog.query.count()
    total_rules = DrugInteraction.query.count()
    
    # Fetch recent logs across all patients
    recent_logs = QueryLog.query.order_by(QueryLog.created_at.desc()).limit(20).all()
    
    # Fetch all registered users
    all_users = User.query.order_by(User.created_at.desc()).all()
    
    return render_template(
        'admin.html',
        total_users=total_users,
        total_logs=total_logs,
        total_rules=total_rules,
        recent_logs=[log.to_dict() for log in recent_logs],
        all_users=[user.to_dict() for user in all_users]
    )

@admin_bp.route('/api/admin/users', methods=['GET'])
def list_users():
    """
    GET /api/admin/users
    Retrieves all registered user profiles.
    """
    users = User.query.all()
    return jsonify([u.to_dict() for u in users]), 200

@admin_bp.route('/api/admin/rules', methods=['POST'])
def add_rule():
    """
    POST /api/admin/rules
    Creates a new custom drug-to-drug clinical safety rule.
    """
    data = request.json or request.form
    drug_a = data.get('drug_a')
    drug_b = data.get('drug_b')
    severity = data.get('severity', 'Moderate')
    description = data.get('description')
    
    if not drug_a or not drug_b or not description:
        return jsonify({'error': 'Missing parameters: drug_a, drug_b, and description are required.'}), 400
        
    # Standardize names lexicographically so A is smaller than B to avoid duplicates
    drugs = sorted([drug_a.strip().capitalize(), drug_b.strip().capitalize()])
    
    try:
        # Check if exists
        existing = DrugInteraction.query.filter_by(drug_a=drugs[0], drug_b=drugs[1]).first()
        if existing:
            existing.severity = severity
            existing.description = description
            db.session.commit()
            return jsonify({'message': 'Existing rule updated successfully.', 'rule': existing.to_dict()}), 200
            
        new_rule = DrugInteraction(
            drug_a=drugs[0],
            drug_b=drugs[1],
            severity=severity,
            description=description
        )
        db.session.add(new_rule)
        db.session.commit()
        return jsonify({'message': 'New clinical safety rule added successfully.', 'rule': new_rule.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/api/admin/notify', methods=['POST'])
def send_alert():
    """
    POST /api/admin/notify
    Dispatches notifications/alerts to specific or all patients.
    """
    data = request.json or request.form
    user_id = data.get('user_id') # 'all' or specific user integer id
    message = data.get('message')
    notification_type = data.get('notification_type', 'tip')
    
    if not message:
        return jsonify({'error': 'Message parameter is required.'}), 400
        
    try:
        dispatched_count = 0
        if user_id == 'all' or not user_id:
            # Send to all users
            users = User.query.filter(User.role != 'admin').all()
            for user in users:
                NotificationService.push_in_app_notification(user.id, message, notification_type)
                
                # Mock email notification if profile has email
                if user.email:
                    NotificationService.send_email_notification(
                        user.email,
                        f"MedQuery Patient Update: Clinical Announcement",
                        f"Dear {user.username},\n\nWe have a new system update for you:\n{message}\n\nBest,\nMedQuery Clinical Team"
                    )
                dispatched_count += 1
        else:
            # Send to specific user
            user = User.query.get(int(user_id))
            if not user:
                return jsonify({'error': 'User not found.'}), 404
            NotificationService.push_in_app_notification(user.id, message, notification_type)
            if user.email:
                NotificationService.send_email_notification(
                    user.email,
                    f"MedQuery Alert: Clinical Alert Notification",
                    f"Dear {user.username},\n\nA notification was posted to your profile:\n{message}\n\nBest,\nMedQuery Clinical Team"
                )
            dispatched_count = 1
            
        return jsonify({'message': f'Notifications successfully sent to {dispatched_count} patients.'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
