"""
Unit tests for pricing engine.
"""
from app.services.pricing_engine import PricingEngine

def test_apply_rounding_0_99():
    engine = PricingEngine(None)
    
    # $12.34 → $11.99
    result = engine._apply_rounding(12.34, "0.99")
    assert result == 11.99
    
    # $50.00 → $49.99
    result = engine._apply_rounding(50.00, "0.99")
    assert result == 49.99

def test_apply_rounding_nearest():
    engine = PricingEngine(None)
    
    # $12.344 → $12.34
    result = engine._apply_rounding(12.344, "nearest")
    assert result == 12.34
    
    # $12.346 → $12.35
    result = engine._apply_rounding(12.346, "nearest")
    assert result == 12.35

