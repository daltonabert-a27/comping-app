from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class AlertRuleCreate(BaseModel):
    name: str
    overpriced_threshold_pct: float = 0.12
    min_comp_count: int = 3
    max_comp_age_days: int = 90
    alert_via_email: bool = True
    alert_via_telegram: bool = False
    telegram_chat_id: Optional[str] = None

class AlertRuleResponse(BaseModel):
    id: int
    name: str
    overpriced_threshold_pct: float
    min_comp_count: int
    max_comp_age_days: int
    alert_via_email: bool
    alert_via_telegram: bool
    telegram_chat_id: Optional[str]
    is_active: bool
    
    class Config:
        from_attributes = True

class AlertResponse(BaseModel):
    id: int
    rule_id: int
    listing_id: Optional[int]
    alert_type: str
    current_price: float
    comp_median: float
    delta_pct: float
    message: str
    sent_at: datetime
    resolved_at: Optional[datetime]
    
    class Config:
        from_attributes = True
