from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.crud import get_db
from app.db.models import CompRun
from app.dependencies import get_current_user
from app.schemas.comps import CompRunCreate, CompRunResponse

router = APIRouter()

@router.post("/comps", response_model=CompRunResponse, status_code=status.HTTP_201_CREATED)
def run_comp(
    payload: CompRunCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    comp_run = CompRun(
        user_id=current_user.id,
        listing_id=payload.listing_id,
        search_query=payload.search_query,
        min_days_back=payload.min_days_back,
        status="processing"
    )
    db.add(comp_run)
    db.commit()
    db.refresh(comp_run)
    return comp_run

@router.get("/comps", response_model=List[CompRunResponse])
def list_comps(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    q = (
        db.query(CompRun)
        .filter(CompRun.user_id == current_user.id)
        .order_by(CompRun.created_at.desc())
        .limit(limit)
    )
    return q.all()

@router.get("/comps/{comp_id}", response_model=CompRunResponse)
def get_comp(
    comp_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    comp = (
        db.query(CompRun)
        .filter(CompRun.id == comp_id, CompRun.user_id == current_user.id)
        .first()
    )
    if not comp:
        raise HTTPException(status_code=404, detail="Comp not found")
    return comp
