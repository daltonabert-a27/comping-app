"""
Pricing engine: compute recommended list price with fee structure, shipping, & margin.
Integrates eBay shipping rates based on price tier.
"""
import json
from typing import Dict, Tuple, Optional
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session
from app.db.models import PricingRule, CompRun
from app.services.ebay_api import EbayClient
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

class PricingEngine:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.ebay_client = EbayClient()
    
    def compute_recommended_price(
        self,
        user_id: int,
        comp_run: CompRun,
        shipping_cost: Optional[float] = None,
        min_margin_pct: Optional[float] = None,
        card_weight_oz: float = 1.0,
    ) -> Tuple[float, Dict]:
        """
        Given a comp run, compute recommended list price.
        
        Formula (iterative to account for fee structure):
        --------
        listing_price such that:
        net_proceeds = listing_price - variable_fee - fixed_fee - shipping_cost >= comp_median + margin
        
        Returns:
        --------
        (recommended_price, reasoning_dict)
        """
        
        # Get user's pricing rules
        pricing_rule = self.db.query(PricingRule).filter_by(user_id=user_id).first()
        if not pricing_rule:
            pricing_rule = self._create_default_pricing_rule(user_id)
        
        var_fee_pct = pricing_rule.variable_fee_pct
        fixed_fee = pricing_rule.fixed_fee_per_card
        
        # Get shipping cost (either provided, hardcoded, or estimate based on price)
        if shipping_cost is None:
            # Estimate shipping cost based on comp price and weight
            comp_price = comp_run.recency_median_price or comp_run.median_price
            if comp_price is None or comp_price == 0:
                shipping_cost = pricing_rule.default_shipping_cost
            else:
                service, cost = self.ebay_client.get_shipping_rate(
                    price=comp_price,
                    weight_oz=card_weight_oz,
                )
                shipping_cost = cost
                logger.info(f"Estimated shipping: {service} @ ${cost:.2f}")
        
        if min_margin_pct is None:
            min_margin_pct = pricing_rule.default_min_margin_pct
        
        # Use recency-weighted median if available, else median
        comp_price = comp_run.recency_median_price or comp_run.median_price
        
        if not comp_price or comp_price == 0:
            return 0.0, {"error": "No valid comp price"}
        
        # Iterative calculation to account for fee structure
        # Start with simple estimate
        estimated_price = comp_price + shipping_cost + fixed_fee + (comp_price * min_margin_pct)
        
        # Iterate to converge on correct listing price
        for iteration in range(5):
            variable_fee_amt = estimated_price * var_fee_pct
            net_needed = comp_price + shipping_cost + variable_fee_amt + fixed_fee + (estimated_price * min_margin_pct)
            estimated_price = net_needed / (1 - var_fee_pct)
        
        # Apply rounding rules
        rounding_strategy = pricing_rule.round_to_nearest_cent
        recommended_price = self._apply_rounding(estimated_price, rounding_strategy)
        
        # Compute actual take-home
        variable_fee_amt = recommended_price * var_fee_pct
        total_fees = variable_fee_amt + fixed_fee
        net_proceeds = recommended_price - shipping_cost - total_fees
        
        reasoning = {
            "comp_median": round(comp_price, 2),
            "variable_fee_pct": var_fee_pct,
            "variable_fee_amt": round(variable_fee_amt, 2),
            "fixed_fee": fixed_fee,
            "total_fees": round(total_fees, 2),
            "shipping_cost": round(shipping_cost, 2),
            "shipping_service": self._get_shipping_service_name(comp_price, card_weight_oz),
            "net_proceeds": round(net_proceeds, 2),
            "net_margin_pct": round((net_proceeds / recommended_price) * 100, 2) if recommended_price > 0 else 0,
            "rounding_strategy": rounding_strategy,
            "confidence_score": comp_run.confidence_score,
            "comp_count": comp_run.comp_count,
        }
        
        return round(recommended_price, 2), reasoning
    
    def _apply_rounding(self, price: float, strategy: str) -> float:
        """Apply rounding strategy to price."""
        d = Decimal(str(price))
        
        if strategy == "0.99":
            # Round to nearest dollar, then subtract $0.01
            rounded = d.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            return float(rounded - Decimal("0.01"))
        elif strategy == "0.49":
            # Round to nearest half-dollar, then subtract $0.01
            rounded = d.quantize(Decimal("0.50"), rounding=ROUND_HALF_UP)
            return float(rounded - Decimal("0.01"))
        else:  # 'nearest'
            return float(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    
    def _get_shipping_service_name(self, price: float, weight_oz: float) -> str:
        """Get shipping service name based on price and weight."""
        service, _ = self.ebay_client.get_shipping_rate(price, weight_oz)
        return service
    
    def _create_default_pricing_rule(self, user_id: int) -> PricingRule:
        """Create a default pricing rule for a new user."""
        rule = PricingRule(
            user_id=user_id,
            variable_fee_pct=self.settings.DEFAULT_VAR_FEE_PCT,
            fixed_fee_per_card=self.settings.DEFAULT_FIXED_FEE,
            default_shipping_cost=self.settings.DEFAULT_SHIPPING_COST,
            default_min_margin_pct=self.settings.DEFAULT_MIN_MARGIN_PCT,
            round_to_nearest_cent=self.settings.DEFAULT_ROUNDING,
        )
        self.db.add(rule)
        self.db.commit()
        return rule


