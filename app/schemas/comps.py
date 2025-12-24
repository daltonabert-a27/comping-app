from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class CompRunCreate(BaseModel):
    """Schema for creating a new comp run."""
    listing_id: Optional[int] = None
    search_query: str = Field(..., description="Search query for eBay")
    min_days_back: int = Field(default=90, ge=1, le=365, description="Days back to search")


class CompRunResponse(BaseModel):
    """Schema for comp run response."""
    id: int
    user_id: int
    listing_id: Optional[int] = None
    search_query: str
    min_days_back: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class CompRequest(BaseModel):
    """Schema for detailed comp request."""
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
    """Schema for individual comp detail."""
    ebay_item_id: Optional[str] = None
    title: str
    price: float
    sold_date: datetime
    grade_service: Optional[str] = None
    grade_numeric: Optional[int] = None
    
    class Config:
        from_attributes = True


class CompResult(BaseModel):
    """Schema for comp result with pricing analysis."""
    comp_run_id: int
    comp_count: int
    median_price: float
    p25_price: Optional[float] = None
    p75_price: Optional[float] = None
    recency_median_price: Optional[float] = None
    confidence_score: float
    recommended_price: float
    reasoning: dict
    details: List[CompDetail]
    created_at: datetime
    
    class Config:
        from_attributes = True
