"""
CRUD utilities.
"""
from sqlalchemy.orm import Session
from fastapi import Depends

def get_db():
    """Dependency: get database session."""
    from app.main import SessionLocal
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
