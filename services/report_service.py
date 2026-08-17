"""
MedQuery Patient Report Aggregator Service
"""

from datetime import datetime, timedelta
from database.connection import db
from models.query_model import QueryLog

class ReportService:
    """
    Compiles audit summaries and builds analytical HTML reports for users.
    """

    @staticmethod
    def compile_patient_summary(session_id=None, days=30):
        """
        Gathers logs and compiles analytical indices.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Build query filter
        q = QueryLog.query
        if session_id:
            q = q.filter(QueryLog.session_id == session_id)
        
        # Fetch all logs in the period
        logs = q.filter(QueryLog.created_at >= cutoff_date).order_by(QueryLog.created_at.desc()).all()
        
        total_queries = len(logs)
        warn_queries = [log for log in logs if log.has_interaction_warnings]
        total_warnings = len(warn_queries)
        
        # Breakdown severity levels
        severity_counts = {
            'none': 0,
            'minor': 0,
            'moderate': 0,
            'major': 0
        }
        for log in logs:
            level = (log.severity_level or 'none').lower()
            if level in severity_counts:
                severity_counts[level] += 1
            else:
                severity_counts['none'] += 1
                
        return {
            'total_queries': total_queries,
            'total_warnings': total_warnings,
            'severity_counts': severity_counts,
            'logs': [log.to_dict() for log in logs],
            'period_days': days,
            'generated_at': datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        }
