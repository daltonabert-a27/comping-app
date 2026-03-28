"""
Alerts service: compare listings to comps, trigger alerts, send notifications.
"""
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from app.db.models import AlertRule, Alert, Listing, CompRun, PricingRule
from app.config import get_settings
import json

class AlertsService:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
    
    def evaluate_rule(
        self,
        rule: AlertRule,
        listing: Listing,
    ) -> Optional[Alert]:
        """
        Evaluate if a listing triggers the rule.
        Return Alert object if triggered, else None.
        """
        
        # Get latest comp for this listing
        latest_comp = (
            self.db.query(CompRun)
            .filter_by(listing_id=listing.id)
            .order_by(CompRun.created_at.desc())
            .first()
        )
        
        if not latest_comp or latest_comp.median_price is None:
            return None  # No comps available
        
        # Check confidence
        if latest_comp.confidence_score < 0.5:
            # Low confidence, skip unless we're monitoring it separately
            pass
        
        # Check comp count
        if latest_comp.comp_count < rule.min_comp_count:
            return None  # Not enough comps
        
        # Check comp age
        if (datetime.utcnow() - latest_comp.created_at).days > rule.max_comp_age_days:
            return None  # Comps too old
        
        if not listing.current_price:
            return None  # No price to compare
        
        # Calculate delta
        median_comp = latest_comp.recency_median_price or latest_comp.median_price
        delta = (listing.current_price - median_comp) / median_comp
        
        # Check if overpriced
        if delta > rule.overpriced_threshold_pct:
            alert = Alert(
                user_id=rule.user_id,
                rule_id=rule.id,
                listing_id=listing.id,
                alert_type="overpriced",
                current_price=listing.current_price,
                comp_median=median_comp,
                delta_pct=delta,
                message=f"{listing.title[:80]}: Listed at ${listing.current_price:.2f}, comps at ${median_comp:.2f} ({delta*100:.1f}% over).",
            )
            return alert
        
        return None
    
    def check_all_listings(self, user_id: int) -> List[Alert]:
        """Check all active listings against all rules for a user."""
        rules = self.db.query(AlertRule).filter_by(user_id=user_id, is_active=True).all()
        listings = self.db.query(Listing).filter_by(user_id=user_id).all()
        
        new_alerts = []
        for rule in rules:
            for listing in listings:
                alert = self.evaluate_rule(rule, listing)
                if alert:
                    # Check if we already have an unresolved alert for this
                    existing = (
                        self.db.query(Alert)
                        .filter_by(rule_id=rule.id, listing_id=listing.id, resolved_at=None)
                        .first()
                    )
                    if not existing:
                        self.db.add(alert)
                        new_alerts.append(alert)
        
        self.db.commit()
        return new_alerts
    
    def dismiss_alert(self, alert_id: int) -> None:
        """Mark alert as resolved."""
        alert = self.db.query(Alert).filter_by(id=alert_id).first()
        if alert:
            alert.resolved_at = datetime.utcnow()
            self.db.commit()
    
    def send_alert_notifications(self, alert: Alert) -> None:
        """Send alert via email and/or Telegram."""
        rule = alert.rule
        
        if rule.alert_via_email:
            self._send_email_alert(alert)
        
        if rule.alert_via_telegram and rule.telegram_chat_id:
            self._send_telegram_alert(alert)
    
    def _send_email_alert(self, alert: Alert) -> None:
        """Send alert via SendGrid (or console in dev)."""
        from app.services.email_service import EmailService
        email_service = EmailService()
        
        subject = f"Comping Alert: {alert.alert_type.upper()} - {alert.listing.title[:50]}"
        message = alert.message
        
        # Get user email (assuming it's username@comping.local or from config)
        user_email = f"{alert.user.username}@comping.local"
        
        email_service.send_alert(user_email, subject, message)
    
    def _send_telegram_alert(self, alert: Alert) -> None:
        """Send alert via Telegram Bot API."""
        import requests
        
        if not self.settings.TELEGRAM_BOT_TOKEN:
            return
        
        rule = alert.rule
        chat_id = rule.telegram_chat_id
        
        message = f"""
🚨 *Comping Alert*
{alert.alert_type.upper()}

{alert.message}

💰 Current Price: ${alert.current_price:.2f}
📊 Comp Median: ${alert.comp_median:.2f}
📈 Delta: {alert.delta_pct*100:.1f}%
"""
        
        url = f"https://api.telegram.org/bot{self.settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown",
        }
        
        try:
            requests.post(url, json=payload, timeout=5)
        except Exception as e:
            print(f"Telegram send error: {e}")

