"""
Email service: send alerts and notifications.
"""
from app.config import get_settings

class EmailService:
    def __init__(self):
        self.settings = get_settings()
    
    def send_alert(self, to_email: str, subject: str, message: str) -> bool:
        """Send alert email."""
        
        if self.settings.SENDGRID_API_KEY:
            return self._send_via_sendgrid(to_email, subject, message)
        else:
            # Fallback: console
            print(f"[EMAIL] To: {to_email}")
            print(f"[EMAIL] Subject: {subject}")
            print(f"[EMAIL] Body: {message}")
            return True
    
    def _send_via_sendgrid(self, to_email: str, subject: str, message: str) -> bool:
        """Send via SendGrid API."""
        try:
            import sendgrid
            from sendgrid.helpers.mail import Mail
            
            mail = Mail(
                from_email=self.settings.SENDGRID_FROM_EMAIL,
                to_emails=to_email,
                subject=subject,
                plain_text_content=message,
            )
            
            sg = sendgrid.SendGridAPIClient(self.settings.SENDGRID_API_KEY)
            response = sg.send(mail)
            
            return response.status_code < 400
        except Exception as e:
            print(f"SendGrid error: {e}")
            return False
