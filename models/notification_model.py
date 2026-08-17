"""
MedQuery Patient Alert/Notification Model
"""

from datetime import datetime
from database.connection import db

class Notification(db.Model):
    """
    ORM Model representing in-app notifications (warnings, clinical tips, and reports).
    """
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default='tip', nullable=False) # 'tip', 'warning', 'report'
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """
        Converts object to dictionary.
        """
        return {
            'id': self.id,
            'user_id': self.user_id,
            'message': self.message,
            'notification_type': self.notification_type,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
