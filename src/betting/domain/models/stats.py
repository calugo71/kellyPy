# Purpose: Base model for performance statistics

from pydantic import BaseModel

class PerformanceStats(BaseModel):
    """Performance statistcs on betting history"""
    total_bets: int = 0
    wins: int = 0
    losses: int = 0
    pushes: int = 0
    pending: int = 0
    total_staked: float = 0.0
    total_profit_loss: float = 0.0
    avg_profit_per_bet: float = 0.0

    @property
    def win_rate(self) -> float:
        """Calculate win rate percentage"""
        settled = self.wins + self.losses
        return (self.wins / settled * 100) if settled > 0 else 0.00

    @property
    def roi(self) -> float:
        """Calculate ROI Percentage"""
        return (self.total_profit_loss / self.total_staked * 100) if self.total_staked > 0 else 0.00
