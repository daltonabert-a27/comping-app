# /app/api/alerts.py

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.crud import get_db
from app.db.models import Alert
from app.dependencies import get_current_user
from app.schemas.alerts import AlertResponse
from app.services.alerts_service import AlertsService

router = APIRouter()


@router.get("/alerts", response_model=List[AlertResponse])
def get_active_alerts(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    alerts = (
        db.query(Alert)
        .filter(Alert.user_id == current_user.id, Alert.resolved_at.is_(None))
        .order_by(Alert.sent_at.desc())
        .all()
    )
    return alerts


@router.get("/alerts/history", response_model=List[AlertResponse])
def get_alert_history(
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    alerts = (
        db.query(Alert)
        .filter(Alert.user_id == current_user.id, Alert.resolved_at.is_not(None))
        .order_by(Alert.sent_at.desc())
        .limit(limit)
        .all()
    )
    return alerts


@router.delete("/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id, Alert.user_id == current_user.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    AlertsService(db).dismiss_alert(alert_id)
    return None
