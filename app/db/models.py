from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    listings = relationship("Listing", cascade="all, delete-orphan")
    comp_runs = relationship("CompRun", cascade="all, delete-orphan")
    alert_rules = relationship("AlertRule", cascade="all, delete-orphan")
    alerts = relationship("Alert", cascade="all, delete-orphan")
    pricing_rules = relationship("PricingRule", cascade="all, delete-orphan")
    ebay_tokens = relationship("EbayToken", cascade="all, delete-orphan", uselist=False)


class EbayToken(Base):
    __tablename__ = "ebay_tokens"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    access_token = Column(String(500), nullable=False)
    refresh_token = Column(String(500), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


class Listing(Base):
    __tablename__ = "listings"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    ebay_item_id = Column(String(255), unique=True, nullable=True, index=True)
    title = Column(String(500), nullable=False)
    current_price = Column(Float, nullable=True)
    
    # Parsed fields
    sport = Column(String(50))
    player = Column(String(255))
    card_year = Column(Integer)
    set_name = Column(String(255))
    subset_parallel = Column(String(255))
    card_number = Column(String(50))
    grade_service = Column(String(20))  # PSA, BGS, SGC, Raw
    grade_numeric = Column(Integer)
    is_auto = Column(Boolean, default=False)
    is_patch = Column(Boolean, default=False)
    is_numbered = Column(Boolean, default=False)
    
    # Pricing config
    shipping_cost = Column(Float, default=2.50)
    min_margin_pct = Column(Float, default=0.15)
    
    # Timestamps
    listed_at = Column(DateTime)
    synced_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")
    comp_runs = relationship("CompRun", cascade="all, delete-orphan")
    alerts = relationship("Alert", cascade="all, delete-orphan")


class CompRun(Base):
    __tablename__ = "comp_runs"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=True)
    query_params = Column(Text)  # JSON
    
    # Results
    comp_count = Column(Integer, default=0)
    median_price = Column(Float)
    p25_price = Column(Float)
    p75_price = Column(Float)
    recency_median_price = Column(Float)
    confidence_score = Column(Float, default=0.0)
    
    # Recommendation
    recommended_price = Column(Float)
    reasoning = Column(Text)  # JSON
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")
    listing = relationship("Listing")
    details = relationship("CompDetail", cascade="all, delete-orphan")


class CompDetail(Base):
    __tablename__ = "comp_details"
    
    id = Column(Integer, primary_key=True)
    comp_run_id = Column(Integer, ForeignKey("comp_runs.id"), nullable=False)
    ebay_item_id = Column(String(255))
    title = Column(String(500))
    price = Column(Float)
    sold_date = Column(DateTime)
    grade_service = Column(String(20))
    grade_numeric = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    comp_run = relationship("CompRun")


class AlertRule(Base):
    __tablename__ = "alert_rules"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255))
    
    # Trigger conditions
    overpriced_threshold_pct = Column(Float, default=0.12)
    min_comp_count = Column(Integer, default=3)
    max_comp_age_days = Column(Integer, default=90)
    
    # Channels
    alert_via_email = Column(Boolean, default=True)
    alert_via_telegram = Column(Boolean, default=False)
    telegram_chat_id = Column(String(255), nullable=True)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")
    alerts = relationship("Alert", cascade="all, delete-orphan")


class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    rule_id = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=True)
    
    alert_type = Column(String(50))  # 'overpriced', 'low_confidence', etc.
    current_price = Column(Float)
    comp_median = Column(Float)
    delta_pct = Column(Float)
    message = Column(Text)
    
    sent_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    
    user = relationship("User")
    rule = relationship("AlertRule")
    listing = relationship("Listing")


class PricingRule(Base):
    __tablename__ = "pricing_rules"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    variable_fee_pct = Column(Float, default=0.1325)
    fixed_fee_per_card = Column(Float, default=0.30)
    default_shipping_cost = Column(Float, default=2.50)
    default_min_margin_pct = Column(Float, default=0.15)
    round_to_nearest_cent = Column(String(20), default="0.99")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")
