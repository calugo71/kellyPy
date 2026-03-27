# Purpose: CLI commands using Click

import asyncio
import click
from rich.console import Console

from ..config.settings import settings
from ..services.analysis_service import AnalysisService
from ..services.book_service import BookService
from ..infrastructure.database.repositories.connection import DatabaseConnection
from ..utils.display import DisplayHelper


console = Console()


@click.group()
@click.version_option(version='0.1.0', prog_name='kelly-betting')
def cli():
    """Kelly Criterion Sports Betting Analyzer

    Analyze MLB, NBA, NFL, NHL, and NCAAF games for positive expected value
    betting opportunities using the Kelly Criterion for optimal bet sizing.
    """
    pass


@cli.command()
def init_db():
    """Initialize the PostgreSQL database tables."""
    console.print("\n[cyan]Initializing database...[/cyan]")
    try:
        db = DatabaseConnection()
        db.init_database()
        console.print("[green]Database initialized successfully![/green]\n")
    except Exception as e:
        console.print(f"[red]Error initializing database: {e}[/red]\n")
        raise click.Abort()


@cli.command()
@click.option('--sport', '-s', type=click.Choice(['mlb', 'nba', 'nfl', 'nhl', 'ncaaf', 'all']), default='all',
              help='Sport to analyze (default: all)')
@click.option('--bankroll', '-b', type=float, default=None,
              help=f'Total bankroll (default: ${settings.DEFAULT_BANKROLL:.0f})')
@click.option('--kelly-fraction', '-k', type=float, default=None,
              help=f'Kelly fraction 0-1 (default: {settings.DEFAULT_KELLY_FRACTION})')
@click.option('--min-ev', '-e', type=float, default=None,
              help=f'Minimum EV percentage (default: {settings.DEFAULT_MIN_EV}%)')
@click.option('--bookmakers', '-m', type=str, default=None,
              help='Comma-separated list of bookmakers')
def analyze(sport, bankroll, kelly_fraction, min_ev, bookmakers):
    """Analyze games and show positive EV betting opportunities."""
    bookmaker_list = bookmakers.split(',') if bookmakers else None

    service = AnalysisService(
        bankroll=bankroll,
        kelly_fraction=kelly_fraction,
        min_ev=min_ev,
        bookmakers=bookmaker_list
    )

    console.print(f"\n[bold cyan]Kelly Betting Analyzer[/bold cyan]")
    console.print(f"Bankroll: ${service.bankroll:,.2f}")
    console.print(f"Kelly Fraction: {service.kelly_fraction}")
    console.print(f"Min EV: {service.min_ev}%")

    bets, third_party = asyncio.run(service.analyze_with_picks(sport))
    service.display_recommendations(bets)
    if third_party:
        service.display_third_party_picks(third_party)


@cli.command()
@click.option('--sport', '-s', type=click.Choice(['mlb', 'nba', 'nfl', 'nhl', 'ncaaf', 'all']), default='all',
              help='Sport to analyze')
@click.option('--bankroll', '-b', type=float, default=None,
              help='Total bankroll')
def track(sport, bankroll):
    """Analyze games and interactively record placed bets."""
    service = AnalysisService(bankroll=bankroll)

    if sport == 'all':
        bets = asyncio.run(service.analyze_all())
    else:
        bets = asyncio.run(service.analyze_sport(sport))

    if not bets:
        return

    service.display_recommendations(bets)

    while True:
        selection = service.display.prompt_bet_selection()

        if selection.lower() == 'done':
            break

        try:
            idx = int(selection) - 1
            if 0 <= idx < len(bets):
                bet = bets[idx]
                suggested_stake = (bet.bet_size_pct / 100) * service.bankroll
                stake = service.display.prompt_stake_amount(suggested_stake)
                service.record_bet(bet, stake)
            else:
                console.print("[red]Invalid selection.[/red]")
        except ValueError:
            console.print("[red]Please enter a number or 'done'.[/red]")

    console.print("\n[green]Done recording bets.[/green]\n")


@cli.command()
def settle():
    """Settle pending bets with results."""
    service = AnalysisService()
    pending = service.get_pending_bets()

    if not pending:
        console.print("\n[yellow]No pending bets to settle.[/yellow]\n")
        return

    console.print(f"\n[bold]Found {len(pending)} pending bet(s):[/bold]\n")
    service.display.show_bet_history_table(pending)

    for bet in pending:
        console.print(f"\nBet #{bet.bet_id}: {bet.bet_team} @ {bet.bookmaker} (${bet.stake:.2f})")
        result = service.display.prompt_bet_result()

        if result != 'skip':
            service.settle_bet(bet.bet_id, result)

    console.print("\n[green]Done settling bets.[/green]\n")


@cli.command()
@click.option('--days', '-d', type=int, default=30,
              help='Number of days to look back (default: 30)')
@click.option('--result', '-r', type=click.Choice(['won', 'lost', 'push', 'pending']),
              default=None, help='Filter by result')
def history(days, result):
    """View bet history."""
    service = AnalysisService()
    console.print(f"\n[bold]Bet History (Last {days} days)[/bold]")
    service.show_history(days=days, result_filter=result)


@cli.command()
def stats():
    """Show betting performance statistics and financial dashboard."""
    service = AnalysisService()
    service.show_statistics()


@cli.command()
@click.argument('book')
@click.argument('amount', type=float)
@click.option('--note', '-n', type=str, default=None, help='Optional note')
def deposit(book, amount, note):
    """Record a deposit to a sportsbook (book: dk/fd/mg/cz)."""
    try:
        book_service = BookService()
        book_service.record_deposit(book, amount, note)
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('book')
@click.argument('amount', type=float)
@click.option('--note', '-n', type=str, default=None, help='Optional note')
def withdraw(book, amount, note):
    """Record a withdrawal from a sportsbook (book: dk/fd/mg/cz)."""
    try:
        book_service = BookService()
        book_service.record_withdrawal(book, amount, note)
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise click.Abort()


@cli.command()
def audit():
    """Show Kelly betting audit with per-sport performance and suggestions."""
    from ..infrastructure.database.repositories.stats_repository import StatsRepository

    stats_repo = StatsRepository()
    display = DisplayHelper()
    per_sport = stats_repo.get_per_sport_stats()

    if not per_sport:
        console.print("\n[yellow]No settled bets found.[/yellow]\n")
        return

    audit_rows = []
    for sport, s in per_sport.items():
        wins, losses, pushes = int(s['wins']), int(s['losses']), int(s['pushes'])
        total = int(s['total'])
        staked = float(s['staked'])
        pl = float(s['pl'])

        decided = wins + losses
        win_pct = (wins / decided * 100) if decided > 0 else 0.0
        roi = (pl / staked * 100) if staked > 0 else 0.0
        record = f"{wins}-{losses}" + (f"-{pushes}" if pushes else "")

        current_kelly = settings.get_kelly_fraction(sport)

        if total < 10:
            suggested = "Need more data"
        elif win_pct > 70:
            suggested = min(current_kelly + 0.05, 0.50)
        elif win_pct >= 60:
            suggested = current_kelly
        elif win_pct >= 50:
            suggested = max(current_kelly - 0.05, 0.10)
        else:
            suggested = max(current_kelly - 0.10, 0.10)

        audit_rows.append({
            'sport': sport,
            'record': record,
            'win_pct': win_pct,
            'roi': roi,
            'current_kelly': current_kelly,
            'suggested_kelly': suggested,
        })

    display.show_audit_table(audit_rows)


@cli.command()
def balances():
    """Show current balance for each sportsbook."""
    book_service = BookService()
    display = DisplayHelper()
    balances = book_service.get_book_balances()
    display.show_balances_table(balances)


if __name__ == '__main__':
    cli()
