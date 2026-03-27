from typing import Dict, Optional
from rich.console import Console

from ..config.settings import settings
from ..domain.models.transaction import Transaction
from ..domain.models.stats import BookBalance, DashboardStats
from ..infrastructure.database.repositories.transaction_repository import TransactionRepository
from ..infrastructure.database.repositories.stats_repository import StatsRepository


class BookService:
    """Manages per-book finances: deposits, withdrawals, balances, dashboard."""

    def __init__(self):
        self.txn_repo = TransactionRepository()
        self.stats_repo = StatsRepository()
        self.console = Console()

    def resolve_book(self, book_input: str) -> str:
        """Resolve a short code or full name to canonical book name."""
        lower = book_input.lower()
        if lower in settings.BOOK_SHORT_CODES:
            return settings.BOOK_SHORT_CODES[lower]
        if lower in settings.SUPPORTED_BOOKS:
            return lower
        raise ValueError(
            f"Unknown book '{book_input}'. "
            f"Use: {', '.join(settings.BOOK_SHORT_CODES.keys())} or full names."
        )

    def record_deposit(self, book: str, amount: float, note: Optional[str] = None) -> int:
        canonical = self.resolve_book(book)
        txn = Transaction(book=canonical, txn_type='deposit', amount=amount, note=note)
        txn_id = self.txn_repo.save(txn)
        display = settings.BOOK_DISPLAY_NAMES.get(canonical, canonical)
        self.console.print(f"[green]Deposit #{txn_id}: ${amount:.2f} → {display}[/green]")
        return txn_id

    def record_withdrawal(self, book: str, amount: float, note: Optional[str] = None) -> int:
        canonical = self.resolve_book(book)
        txn = Transaction(book=canonical, txn_type='withdrawal', amount=amount, note=note)
        txn_id = self.txn_repo.save(txn)
        display = settings.BOOK_DISPLAY_NAMES.get(canonical, canonical)
        self.console.print(f"[yellow]Withdrawal #{txn_id}: ${amount:.2f} ← {display}[/yellow]")
        return txn_id

    def get_book_balances(self) -> Dict[str, float]:
        """Get current balance per book (deposits - withdrawals + bet P/L)."""
        txn_totals = self.txn_repo.get_book_totals()
        bet_stats = self.stats_repo.get_per_book_bet_stats()

        balances = {}
        for book in settings.SUPPORTED_BOOKS:
            txn = txn_totals.get(book, {'total_deposited': 0, 'total_withdrawn': 0})
            bet = bet_stats.get(book, {'net_pl': 0})
            balance = txn['total_deposited'] - txn['total_withdrawn'] + float(bet['net_pl'])
            if balance != 0 or book in txn_totals:
                balances[book] = balance

        return balances

    def get_dashboard(self) -> DashboardStats:
        """Assemble full financial dashboard from transactions + bet stats."""
        txn_totals = self.txn_repo.get_book_totals()
        bet_stats = self.stats_repo.get_per_book_bet_stats()
        yesterday = self.stats_repo.get_yesterday_pl()

        books = {}
        for book in settings.SUPPORTED_BOOKS:
            txn = txn_totals.get(book, {'total_deposited': 0, 'total_withdrawn': 0})
            bet = bet_stats.get(book, {
                'wins': 0, 'losses': 0, 'pushes': 0, 'total_bets': 0, 'net_pl': 0,
            })
            ypl = yesterday.get(book, 0.0)

            # Only include books that have activity
            if txn['total_deposited'] > 0 or float(bet.get('net_pl', 0)) != 0:
                books[book] = BookBalance(
                    book=book,
                    total_deposited=txn['total_deposited'],
                    total_withdrawn=txn['total_withdrawn'],
                    bet_profit_loss=float(bet['net_pl']),
                    wins=bet['wins'],
                    losses=bet['losses'],
                    pushes=bet['pushes'],
                    total_bets=bet['total_bets'],
                    yesterday_pl=ypl,
                )

        return DashboardStats(books=books)
