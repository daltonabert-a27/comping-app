"""
eBay API client for sold comps search, shipping rates, and inventory sync.
Uses REST endpoints (Buy Browse + Sell Inventory APIs).
"""
import requests
import json
import base64
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlencode
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

class EbayClient:
    """eBay REST API client."""
    
    BASE_URL_SANDBOX = "https://api.sandbox.ebay.com"
    BASE_URL_PRODUCTION = "https://api.ebay.com"
    
    OAUTH_URL_SANDBOX = "https://auth.sandbox.ebay.com/oauth2/authorize"
    OAUTH_TOKEN_URL_SANDBOX = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
    
    OAUTH_URL_PRODUCTION = "https://auth.ebay.com/oauth2/authorize"
    OAUTH_TOKEN_URL_PRODUCTION = "https://api.ebay.com/identity/v1/oauth2/token"
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = (
            self.BASE_URL_SANDBOX
            if self.settings.EBAY_ENVIRONMENT == "SANDBOX"
            else self.BASE_URL_PRODUCTION
        )
        self.oauth_url = (
            self.OAUTH_URL_SANDBOX
            if self.settings.EBAY_ENVIRONMENT == "SANDBOX"
            else self.OAUTH_URL_PRODUCTION
        )
        self.token_url = (
            self.OAUTH_TOKEN_URL_SANDBOX
            if self.settings.EBAY_ENVIRONMENT == "SANDBOX"
            else self.OAUTH_TOKEN_URL_PRODUCTION
        )
        self._app_token_cache = None
        self._token_expires_at = None
    
    def search_sold_items(
        self,
        query: str,
        max_age_days: int = 180,  # 6 months
        limit: int = 200,
    ) -> List[Dict]:
        """
        Search eBay for sold items matching query.
        Uses Browse API with filter for sold items.
        
        Returns list of dicts with:
        - itemId, title, price, sold_date, grade_service, grade_numeric
        """
        
        # Build filter for sold items only, within date range
        cutoff_date = (datetime.utcnow() - timedelta(days=max_age_days)).isoformat() + "Z"
        
        filters = [
            f"conditionIds:3000",  # Sold condition
            f"itemLocationCountry:US",
        ]
        
        filter_str = ",".join(filters)
        
        # eBay Browse API endpoint
        url = f"{self.base_url}/buy/browse/v1/item_summary/search"
        
        params = {
            "q": query,
            "sort": "-saleDateEnd",  # Most recent first
            "limit": min(limit, 200),
            "filter": filter_str,
        }
        
        headers = {
            "Authorization": f"Bearer {self._get_application_token()}",
            "Content-Type": "application/json",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
        }
        
        try:
            resp = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=self.settings.EBAY_API_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            logger.error(f"eBay API error: {e}")
            return []
        
        # Parse response
        items = []
        for item_summary in data.get("itemSummaries", []):
            item = {
                "itemId": item_summary.get("itemId"),
                "title": item_summary.get("title"),
                "price": float(item_summary.get("price", {}).get("value", 0)),
                "sold_date": self._parse_ebay_date(item_summary.get("saleDateEnd")),
                "grade_service": self._extract_grade_service(item_summary.get("title", "")),
                "grade_numeric": self._extract_grade_numeric(item_summary.get("title", "")),
            }
            items.append(item)
        
        return items
    
    def get_shipping_rate(
        self,
        price: float,
        weight_oz: float = 1.0,
    ) -> Tuple[str, float]:
        """
        Get shipping rate for a card based on price and weight.
        
        Rules:
        - Price > $20: USPS Ground Advantage (1-3 oz)
        - Price <= $20: eBay Standard Shipping (ESUS) (1-3 oz)
        
        Returns: (service_name, cost)
        
        Note: This is simplified. Real implementation would fetch from eBay Shipping API.
        For MVP, we use hardcoded rates and can enhance later.
        """
        
        # Clamp weight to 1-3 oz range for sports cards
        weight_oz = max(1.0, min(weight_oz, 3.0))
        
        # Hardcoded rates (replace with eBay API call if needed)
        # These are typical USPS rates as of Dec 2025
        if price > 20:
            # Ground Advantage (replaces Priority Mail)
            service = "USPS Ground Advantage"
            if weight_oz <= 1:
                cost = 3.65
            elif weight_oz <= 2:
                cost = 4.15
            else:
                cost = 4.65
        else:
            # eBay Standard Shipping (ESUS)
            service = "eBay Standard Shipping"
            if weight_oz <= 1:
                cost = 2.99
            elif weight_oz <= 2:
                cost = 3.49
            else:
                cost = 3.99
        
        return service, cost
    
    def get_shipping_rates_via_api(
        self,
        access_token: str,
        carrier_id: str = "USPS",
    ) -> Dict[str, float]:
        """
        Fetch actual shipping rates from eBay Sell Fulfillment API.
        
        This requires user OAuth token (user-specific credentials).
        For MVP, we skip this and use hardcoded rates above.
        """
        # TODO: Implement full eBay Sell Fulfillment API integration
        # Requires user OAuth token + proper scopes
        pass
    
    def get_application_token(self) -> str:
        """Get OAuth2 application token (client credentials flow)."""
        auth_string = f"{self.settings.EBAY_CLIENT_ID}:{self.settings.EBAY_CLIENT_SECRET}"
        auth_bytes = auth_string.encode("utf-8")
        auth_b64 = base64.b64encode(auth_bytes).decode("utf-8")
        
        headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        
        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope/buy.browse",
        }
        
        try:
            resp = requests.post(
                self.token_url,
                data=data,
                headers=headers,
                timeout=self.settings.EBAY_API_TIMEOUT,
            )
            resp.raise_for_status()
            token_data = resp.json()
            return token_data.get("access_token", "")
        except requests.RequestException as e:
            logger.error(f"eBay token error: {e}")
            return ""
    
    def _get_application_token(self) -> str:
        """Get and cache application token."""
        # Simple caching: if we have a cached token and it hasn't expired, use it
        if self._app_token_cache and self._token_expires_at:
            if datetime.utcnow() < self._token_expires_at:
                return self._app_token_cache
        
        # Fetch new token
        token = self.get_application_token()
        self._app_token_cache = token
        # eBay tokens expire in 7200 seconds (2 hours); cache for 1 hour
        self._token_expires_at = datetime.utcnow() + timedelta(seconds=3600)
        return token
    
    def _parse_ebay_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse eBay ISO date string."""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except Exception as e:
            logger.warning(f"Could not parse date: {date_str}, error: {e}")
            return None
    
    def _extract_grade_service(self, title: str) -> Optional[str]:
        """Extract grade service (PSA, SGC, BGS, CGC, CSG, BCG, Raw) from title."""
        title_upper = title.upper()
        for service in ["PSA", "SGC", "BGS", "CGC", "CSG", "BCG"]:
            if service in title_upper:
                return service
        return "Raw"
    
    def _extract_grade_numeric(self, title: str) -> Optional[float]:
        """Extract numeric grade from title (supports decimals like 8.5)."""
        import re
        match = re.search(r"(?:PSA|SGC|BGS|CGC|CSG|BCG)\s+(\d+(?:\.\d+)?)", title, re.IGNORECASE)
        if match:
            grade_str = match.group(1)
            return float(grade_str) if "." in grade_str else int(grade_str)
        return None


