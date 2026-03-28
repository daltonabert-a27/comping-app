"""
Scheduled job implementations.
"""
from sqlalchemy.orm import Session
from app.db.models import User
from app.services.alerts_service import AlertsService
from app.db.crud import get_db

def daily_alert_check():
    """Check all users' listings and fire alerts."""
    db: Session = next(get_db())
    
    try:
        users = db.query(User).all()
        
        for user in users:
            alerts_service = AlertsService(db)
            new_alerts = alerts_service.check_all_listings(user.id)
            
            for alert in new_alerts:
                alerts_service.send_alert_notifications(alert)
    finally:
        db.close()
