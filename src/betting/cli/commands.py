# Purpose: CLI commands using Click

import asyncio
import click
from rich.console import Console

from ..config.settings import settings
from ..services.analysis_service import AnalysisService
from ..services.book_service import BookService
from ..services.pick_builder_service import run_pick_builder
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
@click.option('--book-bankrolls', '-bb', type=str, default=None,
              help='Per-book bankrolls as comma-separated values in order: dk,fd,cz,mg')
def analyze(sport, bankroll, kelly_fraction, min_ev, bookmakers, book_bankrolls):
    """Analyze games and show positive EV betting opportunities."""
    bookmaker_list = bookmakers.split(',') if bookmakers else None

    parsed_bankrolls = None
    if book_bankrolls:
        book_order = ['draftkings', 'fanduel', 'caesars', 'betmgm']
        values = [float(v.strip()) for v in book_bankrolls.split(',')]
        if len(values) != 4:
            console.print("[red]--book-bankrolls requires exactly 4 values (dk,fd,cz,mg)[/red]")
            raise click.Abort()
        parsed_bankrolls = dict(zip(book_order, values))

    service = AnalysisService(
        bankroll=bankroll,
        kelly_fraction=kelly_fraction,
        min_ev=min_ev,
        bookmakers=bookmaker_list,
        book_bankrolls=parsed_bankrolls,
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
        label = bet.description or bet.bet_team or "unknown"
        book_name = settings.BOOK_DISPLAY_NAMES.get(bet.bookmaker, bet.bookmaker)
        console.print(f"\nBet #{bet.bet_id}: {label} on {book_name} (${bet.stake:.2f} @ {bet.odds:+.0f})")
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
def record():
    """Interactively record a placed bet."""
    from rich.prompt import Prompt
    from datetime import datetime
    from ..domain.models.bet import PlacedBet
    from ..infrastructure.database.repositories.bet_repository import BetRepository

    console.print("\n[bold cyan]Record a Bet[/bold cyan]\n")

    # Book
    book_input = Prompt.ask(
        "Book", choices=['dk', 'fd', 'mg', 'cz']
    )
    book = settings.BOOK_SHORT_CODES[book_input]

    # Sport
    sport = Prompt.ask(
        "Sport", choices=['nba', 'nhl', 'mlb', 'nfl', 'ncaab', 'ncaaf']
    )

    # Game
    game = Prompt.ask("Game (e.g. PHX@PHI)")
    away, home = None, None
    if "@" in game:
        parts = game.split("@")
        away = parts[0].strip()
        home = parts[1].strip()

    # Bet description
    description = Prompt.ask("Bet (e.g. Embiid O 40.5 PRA)")

    # Odds
    odds_input = Prompt.ask("Odds (American, e.g. -110 or +150)")
    odds = float(odds_input)

    # Stake
    stake_input = Prompt.ask("Stake ($)")
    stake = float(stake_input)

    placed_bet = PlacedBet(
        bookmaker=book,
        sport=sport.upper(),
        home_team=home,
        away_team=away,
        description=description,
        odds=odds,
        stake=stake,
        result='pending',
    )

    repo = BetRepository()
    bet_id = repo.save(placed_bet)
    book_name = settings.BOOK_DISPLAY_NAMES.get(book, book)
    console.print(
        f"\n[green]Bet #{bet_id} recorded: {description} on {book_name} "
        f"(${stake:.2f} @ {odds:+.0f})[/green]\n"
    )


@cli.command()
@click.option('--sport', '-s', type=click.Choice(['mlb', 'nba', 'nfl', 'nhl', 'ncaab', 'ncaaf']),
              default=None, help='Sport to add picks for (prompted if omitted)')
def pick(sport):
    """Interactively build third-party picks (no database required).

    Prompts for sport, game, market, player, and bet details, where every
    choice is a typeable lookup over real Odds API values (cached daily in
    data/cache/). Appends entries to data/third_party_picks.json for use
    by the analyze command.
    """
    try:
        asyncio.run(run_pick_builder(sport))
    except KeyboardInterrupt:
        console.print("\n[dim]Cancelled.[/dim]\n")


@cli.command()
def balances():
    """Show current balance for each sportsbook."""
    book_service = BookService()
    display = DisplayHelper()
    balances = book_service.get_book_balances()
    display.show_balances_table(balances)


if __name__ == '__main__':
    cli()
