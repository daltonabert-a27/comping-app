"""
Unit tests for comp engine with grade filtering rules.
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, User, CompRun
from app.services.comp_engine import CompEngine
from app.services.ebay_api import EbayClient
from unittest.mock import MagicMock, patch

@pytest.fixture
def db():
    """In-memory SQLite for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()

@pytest.fixture
def user(db):
    """Create test user."""
    user = User(username="testuser", password_hash="hashed")
    db.add(user)
    db.commit()
    return user

def test_filter_by_grade_psa_exact_match_plus_raw(db, user):
    """Test that PSA grades match exactly + always include raw."""
    mock_ebay = MagicMock(spec=EbayClient)
    engine = CompEngine(db, mock_ebay)
    
    # Mock items: PSA 8, PSA 9, raw, SGC 8
    items = [
        {"itemId": "1", "title": "Card PSA 8", "price": 100, "grade_service": "PSA", "grade_numeric": 8, "sold_date": datetime.utcnow()},
        {"itemId": "2", "title": "Card PSA 9", "price": 150, "grade_service": "PSA", "grade_numeric": 9, "sold_date": datetime.utcnow()},
        {"itemId": "3", "title": "Card Raw", "price": 80, "grade_service": "Raw", "grade_numeric": None, "sold_date": datetime.utcnow()},
        {"itemId": "4", "title": "Card SGC 8", "price": 110, "grade_service": "SGC", "grade_numeric": 8, "sold_date": datetime.utcnow()},
    ]
    
    # Filter for PSA 8
    filtered = engine._filter_by_grade(items, "PSA", 8)
    
    # Should include: PSA 8 (exact match) + Raw (always included)
    assert len(filtered) == 2
    services = [item["grade_service"] for item in filtered]
    assert "PSA" in services
    assert "Raw" in services
    assert "SGC" not in services

def test_filter_by_grade_sgc_exact_one_above_plus_raw(db, user):
    """Test that SGC grades match exact/one-above + always include raw."""
    mock_ebay = MagicMock(spec=EbayClient)
    engine = CompEngine(db, mock_ebay)
    
    # Mock items: SGC 8, SGC 9, BGS 8, CGC 9, raw, PSA 8
    items = [
        {"itemId": "1", "title": "Card SGC 8", "price": 100, "grade_service": "SGC", "grade_numeric": 8, "sold_date": datetime.utcnow()},
        {"itemId": "2", "title": "Card SGC 9", "price": 150, "grade_service": "SGC", "grade_numeric": 9, "sold_date": datetime.utcnow()},
        {"itemId": "3", "title": "Card BGS 8", "price": 105, "grade_service": "BGS", "grade_numeric": 8, "sold_date": datetime.utcnow()},
        {"itemId": "4", "title": "Card CGC 9", "price": 160, "grade_service": "CGC", "grade_numeric": 9, "sold_date": datetime.utcnow()},
        {"itemId": "5", "title": "Card SGC 10", "price": 200, "grade_service": "SGC", "grade_numeric": 10, "sold_date": datetime.utcnow()},
        {"itemId": "6", "title": "Card Raw", "price": 90, "grade_service": "Raw", "grade_numeric": None, "sold_date": datetime.utcnow()},
        {"itemId": "7", "title": "Card PSA 8", "price": 120, "grade_service": "PSA", "grade_numeric": 8, "sold_date": datetime.utcnow()},
    ]
    
    # Filter for SGC 8
    filtered = engine._filter_by_grade(items, "SGC", 8)
    
    # Should include: SGC 8, SGC 9, BGS 8, CGC 9, Raw
    # Should NOT include: SGC 10 (too high), PSA 8 (different grader)
    assert len(filtered) == 5
    
    services_and_grades = [(item["grade_service"], item["grade_numeric"]) for item in filtered]
    assert ("SGC", 8) in services_and_grades
    assert ("SGC", 9) in services_and_grades
    assert ("BGS", 8) in services_and_grades
    assert ("CGC", 9) in services_and_grades
    assert ("Raw", None) in services_and_grades
    assert ("SGC", 10) not in services_and_grades
    assert ("PSA", 8) not in services_and_grades

def test_filter_by_grade_raw_target_includes_all_raw(db, user):
    """Test that when targeting raw, we get all raw (and only raw)."""
    mock_ebay = MagicMock(spec=EbayClient)
    engine = CompEngine(db, mock_ebay)
    
    # Mock items: all raw
    items = [
        {"itemId": "1", "title": "Card Raw", "price": 50, "grade_service": "Raw", "grade_numeric": None, "sold_date": datetime.utcnow()},
        {"itemId": "2", "title": "Card Raw", "price": 60, "grade_service": "Raw", "grade_numeric": None, "sold_date": datetime.utcnow()},
        {"itemId": "3", "title": "Card PSA 8", "price": 100, "grade_service": "PSA", "grade_numeric": 8, "sold_date": datetime.utcnow()},
    ]
    
    # Filter for Raw
    filtered = engine._filter_by_grade(items, "Raw", None)
    
    # Should include: all raw cards
    assert len(filtered) == 2
    assert all(item["grade_service"] == "Raw" for item in filtered)
