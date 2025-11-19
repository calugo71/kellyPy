# Purpose: Base models for games and bookmaker odds

from datetime import datetime
from typing import Dict
from pydantic import BaseModel, Field

class BookmakerOdds(BaseModel):
    """Odds from a single bookmaker"""
    bookmaker: str
    home_odds: float
    away_odds: float
    last_updates: datetime = Field(default_factory=datetime.now)

class Game(BaseModel):
    """A single game with odds from multipls bookmakers"""
    game_id: str
    sport_key: str
    commence_time: datetime
    home_team: str
    away_team: str
    bookmakers: Dict[str, BookmakerOdds] = Field(default_factory=dict)
