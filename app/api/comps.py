"""
Comping routes: run comp searches, fetch history.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.crud import get_db
from app.schemas.comps import CompRequest, CompResult
from app.services.comp_engine import CompEngine
from app.services.pricing_engine import PricingEngine
from app.services.ebay_api import EbayClient
from app.db.models import CompRun
from app.dependencies import get_current_user
import json

router = APIRouter()

@router.post("/comps", response_model=CompResult)
def run_comp(
    req: CompRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Run a comp search."""
    ebay_client = EbayClient()
    comp_engine = CompEngine(db, ebay_client)
    pricing_engine = PricingEngine(db)
    
    # Run comp
    comp_run = comp_engine.run_comp(
        user_id=current_user.id,
        listing_id=None,
        query_params=req.dict(),
    )
    
    # Compute recommended price
    recommended_price, reasoning = pricing_engine.compute_recommended_price(
        user_id=current_user.id,
        comp_run=comp_run,
        shipping_cost=req.shipping_cost,
        min_margin_pct=req.min_margin_pct,
    )
    
    comp_run.recommended_price = recommended_price
    comp_run.reasoning = json.dumps(reasoning)
    db.commit()
    db.refresh(comp_run)
    
    # Build response
    details = [
        {
            "ebay_item_id": d.ebay_item_id,
            "title": d.title,
            "price": d.price,
            "sold_date": d.sold_date,
            "grade_service": d.grade_service,
            "grade_numeric": d.grade_numeric,
        }
        for d in comp_run.details
    ]
    
    return CompResult(
        comp_run_id=comp_run.id,
        comp_count=comp_run.comp_count,
        median_price=comp_run.median_price,
        p25_price=comp_run.p25_price,
        p75_price=comp_run.p75_price,
        recency_median_price=comp_run.recency_median_price,
        confidence_score=comp_run.confidence_score,
        recommended_price=recommended_price,
        reasoning=reasoning,
        details=details,
        created_at=comp_run.created_at,
    )

