from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.crud import get_db
from app.db.models import AlertRule
from app.dependencies import get_current_user
from app.schemas.rules import AlertRuleCreate, AlertRuleResponse

router = APIRouter()

@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(
    payload: AlertRuleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    rule = AlertRule(
        user_id=current_user.id,
        name=payload.name,
        condition_type=payload.condition_type,
        threshold_value=payload.threshold_value,
        is_active=payload.is_active,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule

@router.get("/rules", response_model=List[AlertRuleResponse])
def list_rules(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    rules = (
        db.query(AlertRule)
        .filter(AlertRule.user_id == current_user.id)
        .order_by(AlertRule.created_at.desc())
        .all()
    )
    return rules

@router.patch("/rules/{rule_id}", response_model=AlertRuleResponse)
def update_rule(
    rule_id: int,
    payload: AlertRuleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    rule = (
        db.query(AlertRule)
        .filter(AlertRule.id == rule_id, AlertRule.user_id == current_user.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    rule.name = payload.name
    rule.condition_type = payload.condition_type
    rule.threshold_value = payload.threshold_value
    rule.is_active = payload.is_active
    db.commit()
    db.refresh(rule)
    return rule

@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    rule = (
        db.query(AlertRule)
        .filter(AlertRule.id == rule_id, AlertRule.user_id == current_user.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    db.delete(rule)
    db.commit()
    return None
