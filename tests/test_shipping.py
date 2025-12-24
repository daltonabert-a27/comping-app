"""
Unit tests for shipping rate calculation.
"""
import pytest
from app.services.ebay_api import EbayClient

@pytest.fixture
def ebay_client():
    return EbayClient()

def test_shipping_rate_high_price_ground_advantage(ebay_client):
    """Test Ground Advantage rates for cards > $20."""
    # $30 card, 1 oz
    service, cost = ebay_client.get_shipping_rate(price=30, weight_oz=1.0)
    assert service == "USPS Ground Advantage"
    assert cost == 3.65
    
    # $25 card, 2 oz
    service, cost = ebay_client.get_shipping_rate(price=25, weight_oz=2.0)
    assert service == "USPS Ground Advantage"
    assert cost == 4.15

def test_shipping_rate_low_price_esus(ebay_client):
    """Test eBay Standard Shipping for cards <= $20."""
    # $15 card, 1 oz
    service, cost = ebay_client.get_shipping_rate(price=15, weight_oz=1.0)
    assert service == "eBay Standard Shipping"
    assert cost == 2.99
    
    # $10 card, 3 oz
    service, cost = ebay_client.get_shipping_rate(price=10, weight_oz=3.0)
    assert service == "eBay Standard Shipping"
    assert cost == 3.99

def test_shipping_rate_weight_clamping(ebay_client):
    """Test that weight is clamped to 1-3 oz for sports cards."""
    # 0.5 oz should be treated as 1 oz
    service, cost = ebay_client.get_shipping_rate(price=30, weight_oz=0.5)
    assert cost == 3.65  # Same as 1 oz
    
    # 5 oz should be treated as 3 oz
    service, cost = ebay_client.get_shipping_rate(price=30, weight_oz=5.0)
    assert cost == 4.65  # Same as 3 oz
