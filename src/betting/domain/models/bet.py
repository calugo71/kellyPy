#Purpose: Base model for a Kelly bet and a Placed bet

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class KellyBet(BaseModel):
    """Kelly Cirterion bet recommendation"""
    game_id: str
    home_team: str
    away_team: str
    commence_time: datetime
    recommended_team: str
    bookmaker: str
    odds: float
    win_probability: float
    kelly_fraction: float
    bet_size_pct: float
    expected_value: float
    sport: Optional[str] = None

class PlacedBet(BaseModel):
    """Record of a placed bet"""
    bet_id: Optional[int] = None
    game_id: Optional[str] = None
    home_team: Optional[str] = None
    away_team: Optional[str] = None
    commence_time: Optional[datetime] = None
    bet_team: Optional[str] = None
    bookmaker: str
    odds: float
    stake: float
    win_probability: Optional[float] = None
    expected_value: Optional[float] = None
    description: Optional[str] = None  # e.g. "Embiid O 40.5 PRA"
    placed_at: datetime = Field(default_factory=datetime.now)
    result: Optional[str] = None  # 'won', 'lost', 'push', 'pending'
    profit_loss: Optional[float] = None
    settled_at: Optional[datetime] = None
    sport: Optional[str] = None
