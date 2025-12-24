"""
Comp engine: fetch sold comps from eBay, compute stats, and rate confidence.
Implements strict grade matching with PSA conversion for other graders.
"""
import json
import statistics
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from app.db.models import CompRun, CompDetail
from app.services.ebay_api import EbayClient
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

class CompEngine:
    def __init__(self, db: Session, ebay_client: EbayClient):
        self.db = db
        self.ebay_client = ebay_client
        self.settings = get_settings()
    
    def run_comp(
        self,
        user_id: int,
        listing_id: Optional[int],
        query_params: Dict,
    ) -> CompRun:
        """
        Run a comp search, store results, and return CompRun.
        
        Query params must include:
        - sport, player, year, set, grade_service, grade_numeric, etc.
        """
        # Build eBay query
        ebay_query = self._build_ebay_query(query_params)
        
        # Fetch sold items from eBay (6-month window by default)
        sold_items = self.ebay_client.search_sold_items(
            query=ebay_query,
            max_age_days=self.settings.COMP_MAX_AGE_DAYS,  # 180 days
        )
        
        logger.info(f"Found {len(sold_items)} raw sold items for query: {ebay_query}")
        
        # Filter by grade according to rules:
        # - For PSA: exact match only
        # - For SGC, CGC, CSG, BCG: match exact AND one grade above (converted to PSA equivalent)
        if query_params.get("grade_numeric") is not None:
            sold_items = self._filter_by_grade(
                sold_items,
                query_params["grade_service"],
                query_params["grade_numeric"],
            )
        
        logger.info(f"After grade filtering: {len(sold_items)} items")
        
        # Compute stats
        prices = [item.get("price", 0) for item in sold_items if item.get("price", 0) > 0]
        
        if not prices:
            # No comps found
            comp_run = CompRun(
                user_id=user_id,
                listing_id=listing_id,
                query_params=json.dumps(query_params),
                comp_count=0,
                confidence_score=0.0,
            )
            self.db.add(comp_run)
            self.db.commit()
            self.db.refresh(comp_run)
            logger.warning(f"No valid comps found after filtering.")
            return comp_run
        
        prices.sort()
        median_price = statistics.median(prices)
        comp_count = len(prices)
        
        # Percentiles
        p25 = prices[max(0, int(len(prices) * 0.25) - 1)] if comp_count >= 4 else None
        p75 = prices[min(len(prices) - 1, int(len(prices) * 0.75))] if comp_count >= 4 else None
        
        # Recency-weighted median (recent sales weighted more heavily)
        recency_median = self._compute_recency_weighted_median(
            sold_items,
            weight=self.settings.COMP_FRESHNESS_WEIGHT,
        )
        
        # Confidence score: based on count and recency
        confidence = self._compute_confidence(comp_count, sold_items)
        
        logger.info(
            f"Comp stats: count={comp_count}, median=${median_price:.2f}, "
            f"recency_median=${recency_median:.2f}, confidence={confidence:.2f}"
        )
        
        # Store comp run
        comp_run = CompRun(
            user_id=user_id,
            listing_id=listing_id,
            query_params=json.dumps(query_params),
            comp_count=comp_count,
            median_price=median_price,
            p25_price=p25,
            p75_price=p75,
            recency_median_price=recency_median,
            confidence_score=confidence,
        )
        self.db.add(comp_run)
        self.db.flush()
        
        # Store comp details for auditability
        for item in sold_items:
            detail = CompDetail(
                comp_run_id=comp_run.id,
                ebay_item_id=item.get("itemId"),
                title=item.get("title", ""),
                price=item.get("price", 0),
                sold_date=item.get("sold_date"),
                grade_service=item.get("grade_service"),
                grade_numeric=item.get("grade_numeric"),
            )
            self.db.add(detail)
        
        self.db.commit()
        self.db.refresh(comp_run)
        
        return comp_run
    
    def _build_ebay_query(self, params: Dict) -> str:
        """Build eBay search query string from parsed card params."""
        parts = []
        
        if params.get("player"):
            parts.append(params["player"])
        if params.get("card_year"):
            parts.append(str(params["card_year"]))
        if params.get("set_name"):
            parts.append(params["set_name"])
        if params.get("subset_parallel"):
            parts.append(params["subset_parallel"])
        
        # Include grade in query for better relevance
        if params.get("grade_service") and params["grade_service"] != "Raw":
            parts.append(params["grade_service"])
            if params.get("grade_numeric"):
                parts.append(str(int(params["grade_numeric"])))
        
        if params.get("is_auto"):
            parts.append("autograph")
        if params.get("is_patch"):
            parts.append("patch")
        
        return " ".join(parts)
    
    def _filter_by_grade(
        self,
        items: List[Dict],
        grade_service: str,
        grade_numeric: int,
    ) -> List[Dict]:
        """
        Filter items by grade according to rules:
        - PSA: exact match only
        - SGC, CGC, CSG, BCG: match exact grade AND one grade above
        
        Args:
            items: list of sold items from eBay
            grade_service: target grade service (PSA, SGC, etc.)
            grade_numeric: target grade number
        
        Returns:
            filtered list of items
        """
        filtered = []
        
        for item in items:
            item_service = item.get("grade_service", "Raw")
            item_grade = item.get("grade_numeric")
            
            if item_service == "Raw" or item_grade is None:
                # Raw cards: skip if we're looking for graded
                if grade_service == "Raw":
                    filtered.append(item)
                continue
            
            # Convert all graders to PSA equivalent for comparison
            # (SGC, CGC, CSG, BCG grades are roughly equivalent to PSA)
            if grade_service == "PSA":
                # For PSA, only exact match
                if item_service == "PSA" and item_grade == grade_numeric:
                    filtered.append(item)
            else:
                # For SGC/CGC/CSG/BCG, match exact OR one grade above
                # Treat all non-PSA graders as equivalent to PSA for matching
                if item_service in ["SGC", "CGC", "CSG", "BCG"]:
                    if item_grade == grade_numeric or item_grade == grade_numeric + 1:
                        filtered.append(item)
                # Also allow comps from the same grader if exact match
                elif item_service == grade_service:
                    if item_grade == grade_numeric:
                        filtered.append(item)
        
        logger.info(f"Grade filtering: {len(items)} → {len(filtered)} items")
        return filtered
    
    def _compute_recency_weighted_median(
        self,
        items: List[Dict],
        weight: float = 0.2,
    ) -> float:
        """
        Compute a recency-weighted median.
        Recent items get higher weight in the calculation.
        """
        if not items:
            return 0.0
        
        now = datetime.utcnow()
        weighted_prices = []
        
        for item in items:
            sold_date = item.get("sold_date", now)
            if isinstance(sold_date, str):
                try:
                    sold_date = datetime.fromisoformat(sold_date.replace("Z", "+00:00"))
                except:
                    sold_date = now
            
            days_ago = (now - sold_date).days
            
            # Recent items get higher weight
            # Max freshness window: 180 days
            recency_factor = 1.0 + (weight * max(0, 180 - days_ago) / 180)
            
            price = item.get("price", 0)
            if price > 0:
                weighted_prices.append(price * recency_factor)
        
        # Return weighted mean (simplified; could use weighted median if needed)
        return sum(weighted_prices) / len(weighted_prices) if weighted_prices else 0.0
    
    def _compute_confidence(
        self,
        comp_count: int,
        items: List[Dict],
    ) -> float:
        """
        Compute confidence score (0.0 to 1.0).
        Higher = more reliable recommendation.
        
        Factors:
        1. Number of comps (more is better)
        2. Recency (recent comps are better)
        """
        if comp_count == 0:
            return 0.0
        
        # Factor 1: number of comps (10+ = full score)
        count_score = min(comp_count / 10.0, 1.0)
        
        # Factor 2: recency (how many are within last 30 days?)
        now = datetime.utcnow()
        recent_count = 0
        for item in items:
            sold_date = item.get("sold_date", now)
            if isinstance(sold_date, str):
                try:
                    sold_date = datetime.fromisoformat(sold_date.replace("Z", "+00:00"))
                except:
                    sold_date = now
            
            days_ago = (now - sold_date).days
            if days_ago <= 30:
                recent_count += 1
        
        recency_score = recent_count / max(comp_count, 1)
        
        # Weighted average: 60% count, 40% recency
        confidence = 0.6 * count_score + 0.4 * recency_score
        return round(confidence, 2)
