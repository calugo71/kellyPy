# Purpose: Base model for performance statistics

from typing import Dict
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


class BookBalance(BaseModel):
    """Financial state for a single sportsbook."""
    book: str
    total_deposited: float = 0.0
    total_withdrawn: float = 0.0
    bet_profit_loss: float = 0.0
    wins: int = 0
    losses: int = 0
    pushes: int = 0
    total_bets: int = 0
    yesterday_pl: float = 0.0

    @property
    def current_balance(self) -> float:
        return self.total_deposited - self.total_withdrawn + self.bet_profit_loss


class DashboardStats(BaseModel):
    """Full financial dashboard across all books."""
    books: Dict[str, BookBalance] = {}

    @property
    def total_liquid(self) -> float:
        return sum(b.current_balance for b in self.books.values())

    @property
    def total_deposited(self) -> float:
        return sum(b.total_deposited for b in self.books.values())

    @property
    def total_withdrawn(self) -> float:
        return sum(b.total_withdrawn for b in self.books.values())

    @property
    def net(self) -> float:
        return sum(b.bet_profit_loss for b in self.books.values())

    @property
    def total_wins(self) -> int:
        return sum(b.wins for b in self.books.values())

    @property
    def total_losses(self) -> int:
        return sum(b.losses for b in self.books.values())

    @property
    def total_pushes(self) -> int:
        return sum(b.pushes for b in self.books.values())

    @property
    def total_bets(self) -> int:
        return sum(b.total_bets for b in self.books.values())

    @property
    def win_pct(self) -> float:
        settled = self.total_wins + self.total_losses
        return (self.total_wins / settled * 100) if settled > 0 else 0.0

    @property
    def roi(self) -> float:
        return (self.net / self.total_deposited * 100) if self.total_deposited > 0 else 0.0

    @property
    def yesterday_pl(self) -> float:
        return sum(b.yesterday_pl for b in self.books.values())
