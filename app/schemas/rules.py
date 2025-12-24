from pydantic import BaseModel
from datetime import datetime


class AlertRuleCreate(BaseModel):
    name: str
    condition_type: str
    threshold_value: float
    is_active: bool = True


class AlertRuleResponse(BaseModel):
    id: int
    user_id: int
    name: str
    condition_type: str
    threshold_value: float
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
