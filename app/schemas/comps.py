from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class CompRequest(BaseModel):
    title: Optional[str] = None
    sport: Optional[str] = None
    player: Optional[str] = None
    card_year: Optional[int] = None
    set_name: Optional[str] = None
    subset_parallel: Optional[str] = None
    grade_service: Optional[str] = None
    grade_numeric: Optional[int] = None
    is_auto: bool = False
    is_patch: bool = False
    is_numbered: bool = False
    shipping_cost: float = 2.50
    min_margin_pct: float = 0.15

class CompDetail(BaseModel):
    ebay_item_id: Optional[str]
    title: str
    price: float
    sold_date: datetime
    grade_service: Optional[str]
    grade_numeric: Optional[int]
    
    class Config:
        from_attributes = True

class CompResult(BaseModel):
    comp_run_id: int
    comp_count: int
    median_price: float
    p25_price: Optional[float]
    p75_price: Optional[float]
    recency_median_price: Optional[float]
    confidence_score: float
    recommended_price: float
    reasoning: dict
    details: List[CompDetail]
    created_at: datetime
    
    class Config:
        from_attributes = True

