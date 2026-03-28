"""
Listing title parser: extracts sport, player, year, set, grade, etc.
Uses rule-based patterns + fallback to manual override.
"""
import re
from typing import Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class ParsedCard:
    sport: Optional[str] = None
    player: Optional[str] = None
    card_year: Optional[int] = None
    set_name: Optional[str] = None
    subset_parallel: Optional[str] = None
    card_number: Optional[str] = None
    grade_service: Optional[str] = None  # PSA, SGC, BGS, CGC, CSG, Raw
    grade_numeric: Optional[int] = None
    is_auto: bool = False
    is_patch: bool = False
    is_numbered: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "sport": self.sport,
            "player": self.player,
            "card_year": self.card_year,
            "set_name": self.set_name,
            "subset_parallel": self.subset_parallel,
            "card_number": self.card_number,
            "grade_service": self.grade_service,
            "grade_numeric": self.grade_numeric,
            "is_auto": self.is_auto,
            "is_patch": self.is_patch,
            "is_numbered": self.is_numbered,
        }


class CardParser:
    """Parse eBay sports card titles into structured fields."""
    
    SPORTS_PATTERNS = {
        "football": [r"\bNFL\b", r"\bfootball\b", r"\bQB\b", r"\bRB\b", r"\bWR\b"],
        "baseball": [r"\bMLB\b", r"\bbaseball\b", r"\bRookie\b", r"\bCard\b"],
        "basketball": [r"\bNBA\b", r"\bbasketball\b", r"\bJordan\b"],
        "hockey": [r"\bNHL\b", r"\bhockey\b"],
    }
    
    GRADE_PATTERNS = {
        "PSA": r"PSA\s+(\d+(?:\.\d+)?)",
        "SGC": r"SGC\s+(\d+(?:\.\d+)?)",
        "BGS": r"BGS\s+(\d+(?:\.\d+)?)",
        "CGC": r"CGC\s+(\d+(?:\.\d+)?)",
        "CSG": r"CSG\s+(\d+(?:\.\d+)?)",
        "BCG": r"BCG\s+(\d+(?:\.\d+)?)",
        "Raw": r"(?:Raw|Ungraded)",
    }
    
    YEAR_PATTERN = r"(19\d{2}|20\d{2})"
    
    SPECIAL_PATTERNS = {
        "auto": r"auto(?:graph)?",
        "patch": r"patch",
        "numbered": r"(?:/\d+|numbered)",
    }
    
    @classmethod
    def parse(cls, title: str) -> ParsedCard:
        """Parse a title string into structured fields."""
        card = ParsedCard()
        title_upper = title.upper()
        
        # Detect sport
        for sport_name, patterns in cls.SPORTS_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, title_upper, re.IGNORECASE):
                    card.sport = sport_name
                    break
            if card.sport:
                break
        
        # Extract year
        year_match = re.search(cls.YEAR_PATTERN, title)
        if year_match:
            card.card_year = int(year_match.group(1))
        
        # Extract grade (check order: PSA first, then others)
        for grade_service in ["PSA", "SGC", "BGS", "CGC", "CSG", "BCG"]:
            grade_pattern = cls.GRADE_PATTERNS[grade_service]
            match = re.search(grade_pattern, title_upper)
            if match:
                card.grade_service = grade_service
                if match.groups():
                    grade_str = match.group(1)
                    # Handle decimal grades (e.g., "8.5" → 8.5 or 8 depending on how you want to store)
                    card.grade_numeric = float(grade_str) if "." in grade_str else int(grade_str)
                break
        
        if card.grade_service is None:
            card.grade_service = "Raw"
        
        # Extract player (naive: first capitalized word after year/sport indicator)
        # This is a simplified heuristic; real implementation would use NER or a trained model
        words = title.split()
        for i, word in enumerate(words):
            if word and word[0].isupper() and len(word) > 2:
                if not re.match(r"\d", word):
                    card.player = word
                    break
        
        # Extract card number (pattern: #123 or Card 123)
        card_num_match = re.search(r"#(\d+)|Card\s+(\d+)", title, re.IGNORECASE)
        if card_num_match:
            card.card_number = card_num_match.group(1) or card_num_match.group(2)
        
        # Extract set name and subset/parallel (simplified)
        # Look for common patterns: "1989 Topps", "2023 Panini", etc.
        set_match = re.search(
            r"((?:\d{4}\s+)?(?:Topps|Panini|Upper Deck|Leaf|Donruss|Score|Fleer)[^\d]*(?:\d{4})?)",
            title,
            re.IGNORECASE
        )
        if set_match:
            card.set_name = set_match.group(1).strip()
        
        # Extract subset/parallel (e.g., "1st Edition", "Holographic", "Gold", "Chrome")
        subset_patterns = [
            r"(1st Edition|Holographic|Gold|Chrome|Prismatic|Rainbow|Refractor|Autograph|Patch)",
        ]
        for pattern in subset_patterns:
            subset_match = re.search(pattern, title, re.IGNORECASE)
            if subset_match:
                card.subset_parallel = subset_match.group(1)
                break
        
        # Detect special attributes
        if re.search(cls.SPECIAL_PATTERNS["auto"], title_upper):
            card.is_auto = True
        if re.search(cls.SPECIAL_PATTERNS["patch"], title_upper):
            card.is_patch = True
        if re.search(cls.SPECIAL_PATTERNS["numbered"], title_upper):
            card.is_numbered = True
        
        return card


def apply_overrides(parsed: ParsedCard, overrides: Dict[str, Any]) -> ParsedCard:
    """Apply manual overrides to a parsed card."""
    for key, value in overrides.items():
        if hasattr(parsed, key) and value is not None:
            setattr(parsed, key, value)
    return parsed

