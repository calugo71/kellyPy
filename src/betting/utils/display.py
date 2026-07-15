# Purpose: Display helpers for Rich terminal output

from typing import List, Optional
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from ..domain.models.bet import KellyBet, PlacedBet
from ..domain.models.pick import ResolvedPick
from ..domain.models.stats import PerformanceStats, DashboardStats
from ..config.settings import settings

class DisplayHelper:
    """Helper class for displaying data wtih Rich library"""

    def __init__(self):
        self.console = Console()

    def show_recommendations_table(self, bets: List, bankroll: float) -> None:
        """
            Display bet recommendations in a formatted table.

            Args:
                bets: LIst of KellyBet recommendations
                bankroll: total bankroll amount
        """
        if not bets:
            self.console.print("\n[yellow]No Positive EV Bets Found.[/yellow]\n")
            return

        table = Table(title=f"\n{len(bets)} Recommended Bets", show_lines=True)
        table.add_column("#", style="dim", width=3)
        table.add_column("Team", style="cyan")
        table.add_column("vs", style="dim", width=3)
        table.add_column("Book", style="magenta")
        table.add_column("Odds", justify="right", style="green")
        table.add_column("Win %", justify="right")
        table.add_column("EV %", justify="right")
        table.add_column("Kelly %", justify="right")
        table.add_column("Bet Size", justify="right", style="bold green")

        for idx, bet in enumerate(bets, 1):
            opponent = bet.away_team if bet.recommended_team == bet.home_team else bet.home_team
            bet_amount = (bet.bet_size_pct / 100) * bankroll

            table.add_row(
                str(idx),
                bet.recommended_team,
                "vs",
                bet.bookmaker,
                f"{bet.odds:+.0f}",
                f"{bet.win_probability * 100:.1f}%",
                f"{bet.expected_value:.2f}%",
                f"{bet.bet_size_pct:.2f}%",
                f"${bet_amount:.2f}"
            )

        self.console.print(table)

        # Summary
        total_amount = sum((b.bet_size_pct / 100) * bankroll for b in bets)
        self.console.print(f"\n[bold]Total Recommended: ${total_amount:.2f}[/bold]")
        self.console.print(f"Remaining Bankroll: ${bankroll - total_amount:.2f}\n")

    def show_bet_history_table(self, bets: List) -> None:
        """
        Display bet history in a formatted table
        
        Args:
            bets: List of PlacedBet records
        """
        if not bets:
            self.console.print("\n[yellow]No bets found.[/yellow]\n")
            return
        
        table = Table(show_lines=True)
        table.add_column("ID", width=4)
        table.add_column("Date", width=10)
        table.add_column("Book", style="magenta")
        table.add_column("Sport", width=5)
        table.add_column("Game", style="cyan")
        table.add_column("Bet", style="cyan")
        table.add_column("Odds", justify="right")
        table.add_column("Stake", justify="right")
        table.add_column("Result", justify="center")
        table.add_column("P/L", justify="right")

        for bet in bets:
            result_color = {
                'won': 'green',
                'lost': 'red',
                'push': 'yellow',
                'pending': 'dim'
            }.get(bet.result, 'white')

            if bet.profit_loss is not None:
                sign = "+" if bet.profit_loss >= 0 else "-"
                pl_str = f"{sign}${abs(bet.profit_loss):.2f}"
            else:
                pl_str = "-"
            pl_color = 'green' if bet.profit_loss and bet.profit_loss > 0 else 'red' if bet.profit_loss and bet.profit_loss < 0 else 'dim'

            # Use description if available, fall back to bet_team
            bet_label = bet.description or bet.bet_team or "-"
            game_label = "-"
            if bet.away_team and bet.home_team:
                game_label = f"{bet.away_team} @ {bet.home_team}"
            book_name = settings.BOOK_DISPLAY_NAMES.get(bet.bookmaker, bet.bookmaker)

            table.add_row(
                str(bet.bet_id),
                bet.placed_at.strftime('%Y-%m-%d'),
                book_name,
                (bet.sport or "-").upper(),
                game_label,
                bet_label,
                f"{bet.odds:+.0f}",
                f"${bet.stake:.2f}",
                f"[{result_color}]{bet.result or 'pending'}[/{result_color}]",
                f"[{pl_color}]{pl_str}[/{pl_color}]"
            )

        self.console.print(table)
    
    def show_statistics_panel(self, stats) -> None:
        """
        Display performance statistics
        
        Args:
            stats: PerformanceStats object
        """
        self.console.print("\n[bold cyan]Performance Statistics[/bold cyan]\n")
        
        table = Table(show_header=False, box=None)
        table.add_column("Metric", style="bold")
        table.add_column("Value", justify="right", style="cyan")
        
        table.add_row("Total Bets", str(stats.total_bets))
        table.add_row("Wins", f"{stats.wins} ({stats.win_rate:.1f}%)")
        table.add_row("Losses", str(stats.losses))
        table.add_row("Pushes", str(stats.pushes))
        table.add_row("Pending", str(stats.pending))
        table.add_row("Total Staked", f"${stats.total_staked:,.2f}")
        
        pl_color = 'green' if stats.total_profit_loss > 0 else 'red'
        table.add_row("Total P/L", f"[{pl_color}]${stats.total_profit_loss:+,.2f}[/{pl_color}]")
        
        roi_color = 'green' if stats.roi > 0 else 'red'
        table.add_row("ROI", f"[{roi_color}]{stats.roi:+.2f}%[/{roi_color}]")
        table.add_row("Avg P/L per Bet", f"${stats.avg_profit_per_bet:.2f}")
        
        self.console.print(table)
        self.console.print()
    
    def prompt_bet_selection(self) -> str:
        """Prompt user to select a bet number"""
        return Prompt.ask("\nEnter bet number to record (or 'done')")
    
    def prompt_stake_amount(self, suggested: float) -> float:
        """Prompt user for stake amount"""
        stake_input = Prompt.ask(f"Enter stake amount", default=f"{suggested:.2f}")
        return float(stake_input)
    
    def prompt_bet_result(self) -> str:
        """Prompt user for bet result"""
        return Prompt.ask("  Result", choices=['won', 'lost', 'push', 'skip'], default='skip')
    
    def show_third_party_picks_table(
        self, picks: List[ResolvedPick], confidence: float = 0.60
    ) -> None:
        """
        Display third-party picks with per-book odds and Kelly bet sizes.

        Args:
            picks: List of ResolvedPick objects
            confidence: Win probability used for Kelly sizing
        """
        if not picks:
            self.console.print("\n[yellow]No third-party picks resolved.[/yellow]\n")
            return

        title = f"\nThird Party Picks ({confidence * 100:.0f}% Confidence)"
        table = Table(title=title, show_lines=True)
        table.add_column("#", style="dim", width=3)
        table.add_column("Sport", width=5)
        table.add_column("Game", style="cyan")
        table.add_column("Pick", style="bold")
        table.add_column("DraftKings", justify="right")
        table.add_column("FanDuel", justify="right")
        table.add_column("Caesars", justify="right")
        table.add_column("BetMGM", justify="right")

        book_keys = ["draftkings", "fanduel", "caesars", "betmgm"]

        for idx, rp in enumerate(picks, 1):
            game_display = f"{rp.away_team} @ {rp.home_team}"
            # Shorten team names for display
            away_short = rp.away_team.split()[-1] if rp.away_team else ""
            home_short = rp.home_team.split()[-1] if rp.home_team else ""
            game_short = f"{away_short} @ {home_short}"

            cells = [str(idx), rp.pick.sport.upper(), game_short, rp.display_label]

            for bk in book_keys:
                if bk in rp.book_odds:
                    odds = rp.book_odds[bk]
                    bet = rp.book_bet_size.get(bk, 0)
                    cells.append(f"{odds:+.0f} -> ${bet:.2f}")
                else:
                    cells.append("--")

            table.add_row(*cells)

        self.console.print(table)

    def show_dashboard(self, dashboard: DashboardStats) -> None:
        """Display full financial dashboard."""
        self.console.print("\n[bold cyan]Financial Dashboard[/bold cyan]\n")

        # Yesterday's P/L one-liner
        ypl = dashboard.yesterday_pl
        ypl_color = 'green' if ypl > 0 else 'red' if ypl < 0 else 'dim'
        parts = []
        for book, bb in dashboard.books.items():
            if bb.yesterday_pl != 0:
                name = settings.BOOK_DISPLAY_NAMES.get(book, book)
                parts.append(f"{name} {bb.yesterday_pl:+.2f}")
        ypl_detail = f" ({', '.join(parts)})" if parts else ""
        self.console.print(
            f"Yesterday's P/L: [{ypl_color}]${ypl:+,.2f}[/{ypl_color}]{ypl_detail}\n"
        )

        # Book Balances table
        table = Table(title="Book Balances", show_lines=True)
        table.add_column("Book", style="cyan")
        table.add_column("Balance", justify="right", style="bold")
        table.add_column("Deposited", justify="right")
        table.add_column("Withdrawn", justify="right")
        table.add_column("Bet P/L", justify="right")
        table.add_column("Record", justify="right")

        for book in settings.SUPPORTED_BOOKS:
            if book not in dashboard.books:
                continue
            bb = dashboard.books[book]
            name = settings.BOOK_DISPLAY_NAMES.get(book, book)
            bal_color = 'green' if bb.current_balance > 0 else 'red' if bb.current_balance < 0 else 'dim'
            pl_color = 'green' if bb.bet_profit_loss > 0 else 'red' if bb.bet_profit_loss < 0 else 'dim'
            record = f"{bb.wins}-{bb.losses}" + (f"-{bb.pushes}" if bb.pushes else "")
            table.add_row(
                name,
                f"[{bal_color}]${bb.current_balance:,.2f}[/{bal_color}]",
                f"${bb.total_deposited:,.2f}",
                f"${bb.total_withdrawn:,.2f}",
                f"[{pl_color}]${bb.bet_profit_loss:+,.2f}[/{pl_color}]",
                record,
            )

        self.console.print(table)

        # Summary
        self.console.print()
        net_color = 'green' if dashboard.net > 0 else 'red' if dashboard.net < 0 else 'dim'
        roi_color = 'green' if dashboard.roi > 0 else 'red' if dashboard.roi < 0 else 'dim'
        record = f"{dashboard.total_wins}-{dashboard.total_losses}"
        if dashboard.total_pushes:
            record += f"-{dashboard.total_pushes}"
        win_pct = f" ({dashboard.win_pct:.1f}%)" if (dashboard.total_wins + dashboard.total_losses) > 0 else ""

        self.console.print(f"Total Liquid:     ${dashboard.total_liquid:,.2f}")
        self.console.print(f"Total Deposited:  ${dashboard.total_deposited:,.2f}")
        self.console.print(f"Total Withdrawn:  ${dashboard.total_withdrawn:,.2f}")
        self.console.print(f"Net P/L:          [{net_color}]${dashboard.net:+,.2f}[/{net_color}]")
        self.console.print(f"ROI:              [{roi_color}]{dashboard.roi:+.2f}%[/{roi_color}]")
        self.console.print(f"Record:           {record}{win_pct}")
        self.console.print()

    def show_balances_table(self, balances: dict) -> None:
        """Quick per-book balance view."""
        if not balances:
            self.console.print("\n[yellow]No book balances found. Use 'deposit' to fund a book.[/yellow]\n")
            return

        self.console.print()
        table = Table(title="Book Balances", show_lines=True)
        table.add_column("Book", style="cyan")
        table.add_column("Balance", justify="right", style="bold")

        for book in settings.SUPPORTED_BOOKS:
            if book not in balances:
                continue
            name = settings.BOOK_DISPLAY_NAMES.get(book, book)
            bal = balances[book]
            color = 'green' if bal > 0 else 'red' if bal < 0 else 'dim'
            table.add_row(name, f"[{color}]${bal:,.2f}[/{color}]")

        total = sum(balances.values())
        total_color = 'green' if total > 0 else 'red' if total < 0 else 'dim'
        table.add_row("[bold]Total[/bold]", f"[bold {total_color}]${total:,.2f}[/bold {total_color}]")

        self.console.print(table)
        self.console.print()

    def show_audit_table(self, audit_rows: list) -> None:
        """
        Display Kelly audit table with per-sport performance and suggestions.

        Args:
            audit_rows: List of dicts with keys: sport, record, win_pct, roi,
                        current_kelly, suggested_kelly
        """
        if not audit_rows:
            self.console.print("\n[yellow]No settled bets to audit.[/yellow]\n")
            return

        table = Table(title="\nKelly Betting Audit", show_lines=True)
        table.add_column("Sport", style="cyan")
        table.add_column("Record", justify="center")
        table.add_column("Win %", justify="right")
        table.add_column("ROI", justify="right")
        table.add_column("Current Kelly", justify="right")
        table.add_column("Suggested Kelly", justify="right")

        for row in audit_rows:
            win_color = 'green' if row['win_pct'] >= 60 else 'yellow' if row['win_pct'] >= 50 else 'red'
            roi_color = 'green' if row['roi'] > 0 else 'red'
            suggestion = row['suggested_kelly']
            if isinstance(suggestion, str):
                sug_display = f"[dim]{suggestion}[/dim]"
            else:
                changed = suggestion != row['current_kelly']
                sug_color = 'green' if suggestion > row['current_kelly'] else 'red' if suggestion < row['current_kelly'] else 'dim'
                sug_display = f"[{sug_color}]{suggestion:.2f}[/{sug_color}]"

            table.add_row(
                row['sport'],
                row['record'],
                f"[{win_color}]{row['win_pct']:.1f}%[/{win_color}]",
                f"[{roi_color}]{row['roi']:+.1f}%[/{roi_color}]",
                f"{row['current_kelly']:.2f}",
                sug_display,
            )

        self.console.print(table)
        self.console.print()

    def select_from_list(
        self, title: str, options: List[str], details: Optional[List[str]] = None
    ) -> Optional[str]:
        """
        Display a numbered table of options with a typeable lookup prompt.

        Accepts a number to select, free text to search (case-insensitive
        prefix match first, then substring; a single hit selects it, several
        hits re-render the filtered table), or 'q' to cancel.

        Args:
            title: Table title
            options: List of option strings to choose from
            details: Optional detail strings aligned with options

        Returns:
            The selected option string, or None if cancelled
        """
        if not options:
            self.console.print(f"\n[yellow]No options available for {title}.[/yellow]")
            return None

        if details:
            pairs = list(zip(options, details))
        else:
            pairs = [(opt, None) for opt in options]
        current = pairs

        while True:
            table = Table(title=f"\n{title}")
            table.add_column("#", style="dim", width=4)
            table.add_column("Option", style="cyan")
            if details:
                table.add_column("Detail", style="dim")

            for idx, (opt, det) in enumerate(current, 1):
                row = [str(idx), opt]
                if details:
                    row.append(det or "")
                table.add_row(*row)

            self.console.print(table)

            try:
                answer = Prompt.ask("Enter # or type to search (or 'q' to cancel)").strip()
            except KeyboardInterrupt:
                return None

            if answer.lower() == 'q':
                return None

            if not answer:
                continue

            if answer.isdigit():
                idx = int(answer) - 1
                if 0 <= idx < len(current):
                    return current[idx][0]
                self.console.print("[red]Invalid selection.[/red]")
                continue

            answer_lower = answer.lower()
            matches = [p for p in current if p[0].lower().startswith(answer_lower)]
            if not matches:
                matches = [p for p in current if answer_lower in p[0].lower()]

            if len(matches) == 1:
                return matches[0][0]
            if len(matches) > 1:
                current = matches
                continue

            self.console.print(f"[yellow]No match for '{answer}'.[/yellow]")

    def select_line(self, prompt_label: str, points: List[float]) -> Optional[float]:
        """
        Display real book-offered line values and prompt for a selection.

        Accepts a number to select from the list, a free-typed float (with a
        warning if the line is not offered by any book), or 'q' to cancel.

        Args:
            prompt_label: Label describing the lines being selected
            points: Line values offered by the books (deduped and sorted here)

        Returns:
            The selected line value, or None if cancelled
        """
        unique_points = sorted(set(points))

        if unique_points:
            table = Table(title=f"\n{prompt_label}")
            table.add_column("#", style="dim", width=4)
            table.add_column("Line", style="cyan", justify="right")
            for idx, pt in enumerate(unique_points, 1):
                table.add_row(str(idx), str(pt))
            self.console.print(table)
        else:
            self.console.print(
                f"\n[yellow]No book-offered lines found for {prompt_label}.[/yellow]"
            )

        while True:
            try:
                answer = Prompt.ask("Enter # or type a line (or 'q' to cancel)").strip()
            except KeyboardInterrupt:
                return None

            if answer.lower() == 'q':
                return None

            if answer.isdigit() and unique_points:
                idx = int(answer) - 1
                if 0 <= idx < len(unique_points):
                    return unique_points[idx]

            try:
                value = float(answer)
            except ValueError:
                self.console.print("[red]Enter a number from the list, a line value, or 'q'.[/red]")
                continue

            if value not in unique_points:
                self.console.print(
                    f"[yellow]Warning: {value} is not offered by any book and will not resolve.[/yellow]"
                )
            return value

    def confirm_action(self, message: str) -> bool:
        """Ask user for confirmation"""
        return Confirm.ask(message)
