"""
Unit tests for card parser.
"""
from app.services.parser import CardParser

def test_parse_football_card():
    title = "2023 Patrick Mahomes PSA 9 RC"
    card = CardParser.parse(title)
    
    assert card.sport == "football"
    assert card.player == "Patrick"
    assert card.card_year == 2023
    assert card.grade_service == "PSA"
    assert card.grade_numeric == 9

def test_parse_auto_patch():
    title = "LeBron James Auto Patch 1/1 Rookie BGS 10"
    card = CardParser.parse(title)
    
    assert card.player == "LeBron"
    assert card.is_auto == True
    assert card.is_patch == True
    assert card.is_numbered == True
    assert card.grade_service == "BGS"
    assert card.grade_numeric == 10

def test_parse_raw():
    title = "Joe Montana 1989 Topps Raw Card"
    card = CardParser.parse(title)
    
    assert card.grade_service == "Raw"
    assert card.grade_numeric is None
