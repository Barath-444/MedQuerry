"""
MedQuery Patient Notification & Alert Service
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database.connection import db
from models.notification_model import Notification
from models.user_model import User

class NotificationService:
    """
    Handles clinical warning dispatches, patient health tips notifications,
    and mock/real SMS and Email integrations.
    """

    @staticmethod
    def push_in_app_notification(user_id, message, notification_type='tip'):
        """
        Creates and stores a database notification alert.
        """
        try:
            notification = Notification(
                user_id=user_id,
                message=message,
                notification_type=notification_type
            )
            db.session.add(notification)
            db.session.commit()
            print(f"NotificationService: Logged {notification_type} notification for User ID {user_id}: '{message}'")
            return notification
        except Exception as err:
            db.session.rollback()
            print(f"NotificationService Error: Failed to save in-app alert: {err}")
            return None

    @staticmethod
    def send_email_notification(to_email, subject, body):
        """
        Dispatches email alerts. Falls back to console logger if SMTP not configured.
        """
        print(f"\n[EMAIL NOTIFICATION SIMULATOR]")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Body: {body}\n")

        # Optional SMTP dispatch
        smtp_server = os.getenv('SMTP_SERVER')
        smtp_port = os.getenv('SMTP_PORT')
        smtp_user = os.getenv('SMTP_USER')
        smtp_pass = os.getenv('SMTP_PASSWORD')
        sender = os.getenv('SMTP_SENDER', 'alert@medquery.com')

        if smtp_server and smtp_port and smtp_user and smtp_pass:
            try:
                msg = MIMEMultipart()
                msg['From'] = sender
                msg['To'] = to_email
                msg['Subject'] = subject
                msg.attach(MIMEText(body, 'plain'))

                server = smtplib.SMTP(smtp_server, int(smtp_port))
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(sender, to_email, msg.as_string())
                server.quit()
                print("NotificationService: Email dispatched successfully via SMTP.")
                return True
            except Exception as mail_err:
                print(f"NotificationService Warning: SMTP delivery failed: {mail_err}")
        return False

    @staticmethod
    def send_sms_notification(to_phone, message):
        """
        Simulates SMS warning notification logs.
        """
        print(f"\n[SMS NOTIFICATION SIMULATOR]")
        print(f"To Mobile: {to_phone}")
        print(f"Message: {message}\n")
        return True
