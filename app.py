"""
MedQuery Flask Application Factory

Initializes extensions, loads environmental configuration, creates necessary directories,
and registers blueprints for routes.
"""

import os
from flask import Flask, render_template

def create_app(test_config=None):
    """
    Application Factory for MedQuery.
    
    Args:
        test_config (dict, optional): Configuration dictionary for testing overrides.
    
    Returns:
        Flask: Instantiated and configured Flask application.
    """
    app = Flask(__name__, instance_relative_config=True)

    # 1. Configuration Loading
    if test_config is not None:
        app.config.from_mapping(test_config)
    else:
        from config.settings import get_settings
        settings = get_settings()
        app.config.from_object(settings)

    # 2. Directory Scaffolding
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)
    os.makedirs(app.config.get('CHROMA_PERSIST_DIR', 'chroma_db'), exist_ok=True)

    # 3. Database Initialization
    import models
    from database.connection import init_db
    init_db(app)

    # 4. Blueprint Registration
    from routes.chat_routes import chat_bp
    from routes.upload_routes import upload_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.auth_routes import auth_bp
    from routes.admin_routes import admin_bp

    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(upload_bp, url_prefix='/api/upload')
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    # 5. Seed default admin and patient accounts if DB is empty
    with app.app_context():
        try:
            from models.user_model import User
            from database.connection import db
            if User.query.count() == 0:
                admin_user = User(username='admin', email='admin@medquery.com', role='admin')
                admin_user.set_password('admin123')
                patient_user = User(username='patient1', email='patient@medquery.com', phone_number='+1234567890', role='patient')
                patient_user.set_password('patient123')
                db.session.add(admin_user)
                db.session.add(patient_user)
                db.session.commit()
                print("MedQuery: Seeded default admin and patient accounts.")
        except Exception as seed_err:
            print(f"MedQuery Seed Warning: {seed_err}")

    # 6. Auth Guard
    @app.before_request
    def require_login():
        from flask import request, session, redirect, url_for, current_app
        if current_app.config.get('TESTING'):
            return
        # Allow static assets, login, signup endpoints
        open_paths = ['/login', '/signup']
        if request.path.startswith('/static') or request.path in open_paths or request.endpoint == 'static':
            return
        if not session.get('logged_in'):
            return redirect(url_for('auth.login'))

    # 7. Root Routes
    @app.route('/')
    def index():
        """Renders the home/landing portal page."""
        return render_template('index.html')

    @app.route('/reports')
    def reports_page():
        """Renders weekly/monthly patient report page.
        Accepts optional query param `days` (e.g., 7 or 30).
        """
        from flask import request, session
        from services.report_service import ReportService
        # Default to 30 days if not provided or invalid.
        try:
            period = int(request.args.get('days', 30))
        except ValueError:
            period = 30
        # Use the logged‑in username as session identifier for report aggregation.
        user_identifier = session.get('username')
        data = ReportService.compile_patient_summary(
            session_id=user_identifier,
            days=period
        )
        return render_template('reports.html', report=data, period=period)

    # 8. Error Handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('index.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        return "Internal Server Error. Please contact administrator.", 500

    return app
