# Purpose: Models for third-party picks

from typing import Dict, Optional
from pydantic import BaseModel


class ThirdPartyPick(BaseModel):
    """A third-party pick from X/Discord"""
    sport: str
    game: str
    market: str
    direction: Optional[str] = None
    player: Optional[str] = None
    team: Optional[str] = None
    line: Optional[float] = None
    event_id: Optional[str] = None


class ResolvedPick(BaseModel):
    """A pick resolved against the Odds API with book odds and Kelly sizing"""
    pick: ThirdPartyPick
    event_id: str
    home_team: str
    away_team: str
    display_label: str
    book_odds: Dict[str, float] = {}       # bookmaker -> american odds
    book_kelly_pct: Dict[str, float] = {}  # bookmaker -> kelly %
    book_bet_size: Dict[str, float] = {}   # bookmaker -> dollar bet size
