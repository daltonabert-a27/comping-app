import os
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Comping + Repricer"
    DEBUG: bool = os.getenv("DEBUG", "False") == "True"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./comping.db")
    
    # eBay API
    EBAY_CLIENT_ID: str = os.getenv("EBAY_CLIENT_ID", "")
    EBAY_CLIENT_SECRET: str = os.getenv("EBAY_CLIENT_SECRET", "")
    EBAY_REDIRECT_URI: str = os.getenv("EBAY_REDIRECT_URI", "http://localhost:8000/auth/ebay/callback")
    EBAY_ENVIRONMENT: str = os.getenv("EBAY_ENVIRONMENT", "SANDBOX")  # SANDBOX or PRODUCTION
    EBAY_API_TIMEOUT: int = 30
    EBAY_RATE_LIMIT_CALLS: int = 100
    EBAY_RATE_LIMIT_PERIOD: int = 3600  # per hour
    
    # Comp defaults (6 months freshness window per user requirement)
    COMP_MAX_AGE_DAYS: int = 180  # 6 months
    COMP_MIN_COUNT_FOR_CONFIDENCE: int = 3
    COMP_FRESHNESS_WEIGHT: float = 0.2  # recency-weighted median weight
    
    # Pricing defaults
    DEFAULT_VAR_FEE_PCT: float = 0.1325  # 13.25%
    DEFAULT_FIXED_FEE: float = 0.30
    DEFAULT_SHIPPING_COST: float = 2.50  # Fallback if API fails
    DEFAULT_MIN_MARGIN_PCT: float = 0.15  # 15%
    DEFAULT_ROUNDING: str = "0.99"  # '.99', '.49', 'nearest'
    
    # Alert defaults (12% threshold + 3 min comps)
    DEFAULT_OVERPRICED_THRESHOLD_PCT: float = 0.12
    DEFAULT_MIN_ALERT_COMPS: int = 3
    
    # Email (SendGrid)
    SENDGRID_API_KEY: str = os.getenv("SENDGRID_API_KEY", "")
    SENDGRID_FROM_EMAIL: str = os.getenv("SENDGRID_FROM_EMAIL", "noreply@comping.local")
    
    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    
    # Scheduler
    SCHEDULER_ENABLED: bool = os.getenv("SCHEDULER_ENABLED", "True") == "True"
    SCHEDULER_TIMEZONE: str = "America/Chicago"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()
