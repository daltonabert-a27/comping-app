from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class ListingCreate(BaseModel):
    title: str
    current_price: Optional[float] = None
    ebay_item_id: Optional[str] = None
    sport: Optional[str] = None
    player: Optional[str] = None
    card_year: Optional[int] = None
    set_name: Optional[str] = None
    subset_parallel: Optional[str] = None
    card_number: Optional[str] = None
    grade_service: Optional[str] = None
    grade_numeric: Optional[int] = None
    is_auto: bool = False
    is_patch: bool = False
    is_numbered: bool = False
    shipping_cost: float = 2.50
    min_margin_pct: float = 0.15

class ListingUpdate(BaseModel):
    title: Optional[str] = None
    current_price: Optional[float] = None
    sport: Optional[str] = None
    player: Optional[str] = None
    card_year: Optional[int] = None
    set_name: Optional[str] = None
    subset_parallel: Optional[str] = None
    card_number: Optional[str] = None
    grade_service: Optional[str] = None
    grade_numeric: Optional[int] = None
    is_auto: Optional[bool] = None
    is_patch: Optional[bool] = None
    is_numbered: Optional[bool] = None
    shipping_cost: Optional[float] = None
    min_margin_pct: Optional[float] = None

class ListingResponse(BaseModel):
    id: int
    title: str
    current_price: Optional[float]
    ebay_item_id: Optional[str]
    sport: Optional[str]
    player: Optional[str]
    card_year: Optional[int]
    set_name: Optional[str]
    grade_service: Optional[str]
    grade_numeric: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
