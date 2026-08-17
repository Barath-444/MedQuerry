"""
MedQuery User Account Model
"""

from datetime import datetime
from database.connection import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    """
    ORM Model representing patient and administrator accounts.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(100), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone_number = db.Column(db.String(50), nullable=True)
    role = db.Column(db.String(50), default='patient', nullable=False) # 'patient' or 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        """
        Creates hash of plain text password.
        """
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """
        Validates password against hash.
        """
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """
        Converts object to dictionary.
        """
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'phone_number': self.phone_number,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
