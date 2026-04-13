# Purpose: Service layer for orchestrating betting analysis workflow

import asyncio
from typing import List, Optional
from rich.console import Console

from ..config.settings import settings
from ..domain.kelly_calculator import KellyCalculator
from ..domain.models.bet import KellyBet, PlacedBet
from ..domain.models.pick import ResolvedPick
from ..domain.market_mapping import SPORT_KEY_MAP
from ..infrastructure.api.odds_api_client import OddsAPIClient
from ..infrastructure.database.repositories.bet_repository import BetRepository
from ..infrastructure.database.repositories.stats_repository import StatsRepository
from .picks_service import load_picks, resolve_picks
from .book_service import BookService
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
        bookmakers: List[str] = None,
        book_bankrolls: dict = None,
    ):
        self.bankroll = bankroll or settings.DEFAULT_BANKROLL
        self.kelly_fraction = kelly_fraction or settings.DEFAULT_KELLY_FRACTION
        self.min_ev = min_ev or settings.DEFAULT_MIN_EV
        self.bookmakers = bookmakers or self.DEFAULT_BOOKMAKERS
        self._book_bankrolls = book_bankrolls

        self.api_client = OddsAPIClient()
        self.calculator = KellyCalculator(kelly_fraction=self.kelly_fraction)
        self.bet_repo = BetRepository()
        self.stats_repo = StatsRepository()
        self.book_service = BookService()
        self.display = DisplayHelper()
        self.console = Console()

    async def analyze_sport(self, sport: str) -> List[KellyBet]:
        """
        Analyze any sport for positive EV betting opportunities.

        Args:
            sport: Sport name (e.g. 'mlb', 'nba', 'nfl', 'nhl', 'ncaaf')

        Returns:
            List of KellyBet recommendations
        """
        label = sport.upper()
        sport_key = SPORT_KEY_MAP.get(sport)
        if not sport_key:
            self.console.print(f"[red]Unknown sport: {sport}[/red]")
            return []

        # Use per-sport Kelly fraction
        sport_kelly = settings.get_kelly_fraction(label)
        calculator = KellyCalculator(kelly_fraction=sport_kelly)

        self.console.print(f"\n[cyan]Fetching {label} odds...[/cyan]")
        games = await self.api_client.fetch_h2h_odds(sport_key, self.bookmakers)

        if not games:
            self.console.print(f"[yellow]No {label} games found.[/yellow]")
            return []

        self.console.print(f"[green]Found {len(games)} {label} games with odds.[/green]")
        return self._analyze_games(games, sport=label, calculator=calculator)

    async def analyze_mlb(self) -> List[KellyBet]:
        """Analyze MLB games."""
        return await self.analyze_sport("mlb")

    async def analyze_nba(self) -> List[KellyBet]:
        """Analyze NBA games."""
        return await self.analyze_sport("nba")

    async def analyze_nfl(self) -> List[KellyBet]:
        """Analyze NFL games."""
        return await self.analyze_sport("nfl")

    async def analyze_nhl(self) -> List[KellyBet]:
        """Analyze NHL games."""
        return await self.analyze_sport("nhl")

    async def analyze_ncaaf(self) -> List[KellyBet]:
        """Analyze NCAAF games."""
        return await self.analyze_sport("ncaaf")

    async def analyze_all(self) -> List[KellyBet]:
        """
        Analyze all supported sports.

        Returns:
            Combined list of KellyBet recommendations sorted by EV
        """
        results = await asyncio.gather(
            self.analyze_mlb(),
            self.analyze_nba(),
            self.analyze_nfl(),
            self.analyze_nhl(),
            self.analyze_ncaaf(),
        )

        all_bets = [bet for sport_bets in results for bet in sport_bets]
        all_bets.sort(key=lambda x: x.expected_value, reverse=True)
        return all_bets

    def _analyze_games(self, games: List, sport: str = "", calculator: KellyCalculator = None) -> List[KellyBet]:
        """
        Run Kelly analysis on games and filter by minimum EV

        Args:
            games: List of Game objects
            sport: Sport label for log messages
            calculator: Optional sport-specific KellyCalculator

        Returns:
            Filtered list of KellyBet recommendations
        """
        calc = calculator or self.calculator
        recommendations = calc.find_best_bets(games, sport=sport or None)

        # Filter by minimum EV threshold
        filtered = [bet for bet in recommendations if bet.expected_value >= self.min_ev]

        label = f"{sport} " if sport else ""
        self.console.print(
            f"[green]Found {len(filtered)} {label}bets meeting {self.min_ev}% EV threshold.[/green]"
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
        if sport == "all":
            analyze_coro = self.analyze_all()
        else:
            analyze_coro = self.analyze_sport(sport)

        # Get per-book balances for Kelly sizing (skip DB when provided via CLI)
        if self._book_bankrolls:
            book_bankrolls = self._book_bankrolls
        else:
            book_bankrolls = self.book_service.get_book_balances() or None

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
                book_bankrolls=book_bankrolls,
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
            result='pending',
            sport=bet.sport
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
        """Display full financial dashboard, falling back to basic stats."""
        dashboard = self.book_service.get_dashboard()
        if dashboard.books:
            self.display.show_dashboard(dashboard)
        else:
            stats = self.stats_repo.get_performance_stats()
            self.display.show_statistics_panel(stats)

    def show_history(self, days: int = 30, result_filter: str = None) -> None:
        """
        Display bet history

        Args:
            days: Number of days to look back
            result_filter: Optional filter by result ('won', 'lost', 'push', 'pending')
        """
        bets = self.bet_repo.find_by_date_range(days=days, result_filter=result_filter)
        self.display.show_bet_history_table(bets)
