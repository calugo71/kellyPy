# Purpose: Service layer for orchestrating betting analysis workflow

import asyncio
from typing import List, Optional
from rich.console import Console

from ..config.settings import settings
from ..domain.kelly_calculator import KellyCalculator
from ..domain.models.bet import KellyBet, PlacedBet
from ..domain.models.pick import ResolvedPick
from ..infrastructure.api.odds_api_client import OddsAPIClient
from ..infrastructure.database.repositories.bet_repository import BetRepository
from ..infrastructure.database.repositories.stats_repository import StatsRepository
from .picks_service import load_picks, resolve_picks
from ..utils.display import DisplayHelper


class AnalysisService:
    """Orchestrates betting analysis workflow"""

    DEFAULT_BOOKMAKERS = [
        'draftkings',
        'fanduel',
        'betmgm',
        'caesars',
        'pointsbetus',
        'bovada',
        'betonlineag'
    ]

    def __init__(
        self,
        bankroll: float = None,
        kelly_fraction: float = None,
        min_ev: float = None,
        bookmakers: List[str] = None
    ):
        self.bankroll = bankroll or settings.DEFAULT_BANKROLL
        self.kelly_fraction = kelly_fraction or settings.DEFAULT_KELLY_FRACTION
        self.min_ev = min_ev or settings.DEFAULT_MIN_EV
        self.bookmakers = bookmakers or self.DEFAULT_BOOKMAKERS

        self.api_client = OddsAPIClient()
        self.calculator = KellyCalculator(kelly_fraction=self.kelly_fraction)
        self.bet_repo = BetRepository()
        self.stats_repo = StatsRepository()
        self.display = DisplayHelper()
        self.console = Console()

    async def analyze_mlb(self) -> List[KellyBet]:
        """
        Analyze MLB games for positive EV betting opportunities

        Returns:
            List of KellyBet recommendations
        """
        self.console.print("\n[cyan]Fetching MLB odds...[/cyan]")
        games = await self.api_client.fetch_mlb_h2h_odds(self.bookmakers)

        if not games:
            self.console.print("[yellow]No MLB games found.[/yellow]")
            return []

        self.console.print(f"[green]Found {len(games)} games with odds.[/green]")
        return self._analyze_games(games)

    async def analyze_nba(self) -> List[KellyBet]:
        """
        Analyze NBA games for positive EV betting opportunities

        Returns:
            List of KellyBet recommendations
        """
        self.console.print("\n[cyan]Fetching NBA odds...[/cyan]")
        games = await self.api_client.fetch_nba_h2h_odds(self.bookmakers)

        if not games:
            self.console.print("[yellow]No NBA games found.[/yellow]")
            return []

        self.console.print(f"[green]Found {len(games)} games with odds.[/green]")
        return self._analyze_games(games)

    async def analyze_all(self) -> List[KellyBet]:
        """
        Analyze both MLB and NBA games

        Returns:
            Combined list of KellyBet recommendations sorted by EV
        """
        mlb_bets, nba_bets = await asyncio.gather(
            self.analyze_mlb(),
            self.analyze_nba()
        )

        all_bets = mlb_bets + nba_bets
        all_bets.sort(key=lambda x: x.expected_value, reverse=True)
        return all_bets

    def _analyze_games(self, games: List) -> List[KellyBet]:
        """
        Run Kelly analysis on games and filter by minimum EV

        Args:
            games: List of Game objects

        Returns:
            Filtered list of KellyBet recommendations
        """
        recommendations = self.calculator.find_best_bets(games)

        # Filter by minimum EV threshold
        filtered = [bet for bet in recommendations if bet.expected_value >= self.min_ev]

        self.console.print(
            f"[green]Found {len(filtered)} bets meeting {self.min_ev}% EV threshold.[/green]"
        )
        return filtered

    async def analyze_with_picks(self, sport: str = "all"):
        """
        Run existing analysis + third-party picks in parallel.

        Args:
            sport: 'mlb', 'nba', or 'all'

        Returns:
            Tuple of (List[KellyBet], List[ResolvedPick])
        """
        # Build the main analysis coroutine
        if sport == "mlb":
            analyze_coro = self.analyze_mlb()
        elif sport == "nba":
            analyze_coro = self.analyze_nba()
        else:
            analyze_coro = self.analyze_all()

        # Build the picks coroutine
        picks = load_picks()
        if picks:
            self.console.print(f"\n[cyan]Resolving {len(picks)} third-party pick(s)...[/cyan]")
            picks_coro = resolve_picks(
                picks,
                self.api_client,
                win_prob=settings.THIRD_PARTY_WIN_PROB,
                kelly_fraction=self.kelly_fraction,
                bankroll=self.bankroll,
            )
            bets, resolved = await asyncio.gather(analyze_coro, picks_coro)
        else:
            bets = await analyze_coro
            resolved = []

        return bets, resolved

    def display_recommendations(self, bets: List[KellyBet]) -> None:
        """Display bet recommendations using Rich tables"""
        self.display.show_recommendations_table(bets, self.bankroll)

    def display_third_party_picks(self, resolved: List[ResolvedPick]) -> None:
        """Display third-party picks using Rich tables"""
        self.display.show_third_party_picks_table(
            resolved, confidence=settings.THIRD_PARTY_WIN_PROB
        )

    def record_bet(self, bet: KellyBet, stake: float) -> PlacedBet:
        """
        Record a placed bet in the database

        Args:
            bet: KellyBet recommendation that was followed
            stake: Actual stake amount placed

        Returns:
            PlacedBet record with database ID
        """
        placed_bet = PlacedBet(
            game_id=bet.game_id,
            home_team=bet.home_team,
            away_team=bet.away_team,
            commence_time=bet.commence_time,
            bet_team=bet.recommended_team,
            bookmaker=bet.bookmaker,
            odds=bet.odds,
            stake=stake,
            win_probability=bet.win_probability,
            expected_value=bet.expected_value,
            result='pending'
        )

        bet_id = self.bet_repo.save(placed_bet)
        placed_bet.bet_id = bet_id

        self.console.print(f"[green]Bet #{bet_id} recorded successfully.[/green]")
        return placed_bet

    def get_pending_bets(self) -> List[PlacedBet]:
        """Get all pending bets from database"""
        return self.bet_repo.find_pending()

    def settle_bet(self, bet_id: int, result: str) -> Optional[float]:
        """
        Settle a pending bet with its result

        Args:
            bet_id: ID of the bet to settle
            result: 'won', 'lost', or 'push'

        Returns:
            Profit/loss amount or None if bet not found
        """
        pending = self.bet_repo.find_pending()
        bet = next((b for b in pending if b.bet_id == bet_id), None)

        if not bet:
            self.console.print(f"[red]Bet #{bet_id} not found or already settled.[/red]")
            return None

        # Calculate profit/loss
        if result == 'won':
            if bet.odds > 0:
                profit_loss = bet.stake * (bet.odds / 100)
            else:
                profit_loss = bet.stake * (100 / abs(bet.odds))
        elif result == 'lost':
            profit_loss = -bet.stake
        else:  # push
            profit_loss = 0.0

        self.bet_repo.update_result(bet_id, result, profit_loss)

        color = 'green' if profit_loss > 0 else 'red' if profit_loss < 0 else 'yellow'
        self.console.print(
            f"[{color}]Bet #{bet_id} settled: {result} (${profit_loss:+.2f})[/{color}]"
        )
        return profit_loss

    def show_statistics(self) -> None:
        """Display betting performance statistics"""
        stats = self.stats_repo.get_performance_stats()
        self.display.show_statistics_panel(stats)

    def show_history(self, days: int = 30, result_filter: str = None) -> None:
        """
        Display bet history

        Args:
            days: Number of days to look back
            result_filter: Optional filter by result ('won', 'lost', 'push', 'pending')
        """
        from datetime import datetime, timedelta

        start_date = datetime.now() - timedelta(days=days)
        end_date = datetime.now()

        bets = self.bet_repo.find_by_date_range(start_date, end_date, result_filter)
        self.display.show_bet_history_table(bets)
