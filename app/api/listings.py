# /app/api/listings.py

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.crud import get_db
from app.db.models import Listing
from app.dependencies import get_current_user
from app.schemas.listings import ListingCreate, ListingUpdate, ListingResponse

router = APIRouter()


@router.get("/listings", response_model=List[ListingResponse])
def list_listings(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Return newest first
    q = (
        db.query(Listing)
        .filter(Listing.user_id == current_user.id)
        .order_by(Listing.created_at.desc())
        .limit(limit)
    )
    return q.all()


@router.post("/listings", response_model=ListingResponse, status_code=status.HTTP_201_CREATED)
def create_listing(
    payload: ListingCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    listing = Listing(
        user_id=current_user.id,
        ebay_item_id=payload.ebay_item_id,
        title=payload.title,
        current_price=payload.current_price,
        sport=payload.sport,
        player=payload.player,
        card_year=payload.card_year,
        set_name=payload.set_name,
        subset_parallel=payload.subset_parallel,
        card_number=payload.card_number,
        grade_service=payload.grade_service,
        grade_numeric=payload.grade_numeric,
        is_auto=payload.is_auto,
        is_patch=payload.is_patch,
        is_numbered=payload.is_numbered,
        shipping_cost=payload.shipping_cost,
        min_margin_pct=payload.min_margin_pct,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


@router.patch("/listings/{listing_id}", response_model=ListingResponse)
def update_listing(
    listing_id: int,
    payload: ListingUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    listing = (
        db.query(Listing)
        .filter(Listing.id == listing_id, Listing.user_id == current_user.id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    data = payload.dict(exclude_unset=True)

    for k, v in data.items():
        setattr(listing, k, v)

    db.commit()
    db.refresh(listing)
    return listing


@router.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    listing = (
        db.query(Listing)
        .filter(Listing.id == listing_id, Listing.user_id == current_user.id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    db.delete(listing)
    db.commit()
    return None
