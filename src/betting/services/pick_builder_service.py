# Purpose: Interactive builder for third-party picks using cached Odds API data (no database required)

import json
import os
from typing import Dict, List, Optional

from rich.console import Console
from rich.prompt import Prompt, Confirm

from ..domain.models.pick import ThirdPartyPick
from ..domain.market_mapping import (
    MARKET_MAP,
    SPORT_KEY_MAP,
    SPORT_MARKETS,
    GAME_LEVEL_SHORTHANDS,
)
from ..infrastructure.api.odds_api_client import OddsAPIClient
from ..utils.display import DisplayHelper
from .picks_service import (
    PICKS_FILE,
    BOOKS,
    GAME_ODDS_MARKETS,
    load_picks,
    extract_odds_for_pick,
)

console = Console()


def _save_picks(picks: List[ThirdPartyPick]) -> None:
    """
    Write picks to PICKS_FILE atomically (temp file + os.replace).

    Args:
        picks: Full list of picks to persist
    """
    path = os.path.abspath(PICKS_FILE)
    data = [p.model_dump(exclude_none=True) for p in picks]
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, path)


def _format_pick_summary(pick: ThirdPartyPick) -> str:
    """Build a compact one-line summary of a pick."""
    parts = [pick.sport, pick.game, pick.market]
    if pick.team:
        parts.append(pick.team)
    if pick.player:
        parts.append(pick.player)
    if pick.direction:
        parts.append(pick.direction)
    if pick.line is not None:
        parts.append(str(pick.line))
    return " | ".join(parts)


def _select_event(display: DisplayHelper, events: List[Dict]) -> Optional[Dict]:
    """
    Prompt the user to select a game from the sport's upcoming events.

    Args:
        display: DisplayHelper for the selection prompt
        events: Event dicts from the Odds API

    Returns:
        The selected event dict, or None if cancelled
    """
    labels: List[str] = []
    details: List[str] = []
    label_to_event: Dict[str, Dict] = {}

    for event in events:
        label = f"{event.get('away_team', '')} @ {event.get('home_team', '')}"
        commence = event.get("commence_time", "")
        if label in label_to_event:
            # Disambiguate doubleheaders by commence time
            label = f"{label} ({commence})"
        labels.append(label)
        details.append(commence)
        label_to_event[label] = event

    selected = display.select_from_list("Select Game", labels, details)
    if selected is None:
        return None
    return label_to_event[selected]


def _collect_spread_points(event_odds: Optional[Dict], team: str) -> List[float]:
    """Collect spread points offered for a team across BOOKS."""
    points: List[float] = []
    if not event_odds:
        return points
    for bookmaker in event_odds.get("bookmakers", []):
        if bookmaker.get("key") not in BOOKS:
            continue
        for market in bookmaker.get("markets", []):
            if market.get("key") != "spreads":
                continue
            for outcome in market.get("outcomes", []):
                if outcome.get("name") == team and outcome.get("point") is not None:
                    points.append(float(outcome["point"]))
    return points


def _collect_total_points(event_odds: Optional[Dict], direction: str) -> List[float]:
    """Collect totals points offered for a direction (over/under) across BOOKS."""
    points: List[float] = []
    if not event_odds:
        return points
    for bookmaker in event_odds.get("bookmakers", []):
        if bookmaker.get("key") not in BOOKS:
            continue
        for market in bookmaker.get("markets", []):
            if market.get("key") != "totals":
                continue
            for outcome in market.get("outcomes", []):
                if (
                    outcome.get("name", "").lower() == direction.lower()
                    and outcome.get("point") is not None
                ):
                    points.append(float(outcome["point"]))
    return points


def _collect_prop_players(event_odds: Dict, api_market: str) -> List[str]:
    """Collect unique player names from a prop market's outcomes across BOOKS."""
    players: List[str] = []
    seen = set()
    for bookmaker in event_odds.get("bookmakers", []):
        if bookmaker.get("key") not in BOOKS:
            continue
        for market in bookmaker.get("markets", []):
            if market.get("key") != api_market:
                continue
            for outcome in market.get("outcomes", []):
                # description holds the player name; fall back to outcome name
                name = outcome.get("description") or outcome.get("name", "")
                if name and name not in seen:
                    seen.add(name)
                    players.append(name)
    return sorted(players)


def _collect_prop_points(
    event_odds: Dict, api_market: str, player: str, direction: str
) -> List[float]:
    """Collect prop line points offered for a player and direction across BOOKS."""
    points: List[float] = []
    for bookmaker in event_odds.get("bookmakers", []):
        if bookmaker.get("key") not in BOOKS:
            continue
        for market in bookmaker.get("markets", []):
            if market.get("key") != api_market:
                continue
            for outcome in market.get("outcomes", []):
                desc = outcome.get("description")
                name = outcome.get("name", "")
                if (desc or name) != player:
                    continue
                if desc and direction and name.lower() != direction.lower():
                    continue
                if outcome.get("point") is not None:
                    points.append(float(outcome["point"]))
    return points


def _warn_duplicate_last_names(players: List[str]) -> None:
    """Warn when multiple players share a last name (matching is last-name based)."""
    last_name_counts: Dict[str, int] = {}
    for player in players:
        last = player.split()[-1].lower()
        last_name_counts[last] = last_name_counts.get(last, 0) + 1
    dupes = [ln for ln, count in last_name_counts.items() if count > 1]
    if dupes:
        console.print(
            f"[yellow]Warning: multiple players share a last name "
            f"({', '.join(dupes)}); pick matching is last-name based and may be ambiguous.[/yellow]"
        )


async def _get_game_odds_for_event(
    client: OddsAPIClient, sport_key: str, event_id: str
) -> Optional[Dict]:
    """
    Fetch game-level odds for the sport and return the entry for one event.

    Args:
        client: Odds API client
        sport_key: Odds API sport key
        event_id: Event to pull from the sport-wide response

    Returns:
        The event's odds dict, or None if not present
    """
    console.print("[dim]Fetching game lines (cached for today)...[/dim]")
    game_odds_data = await client.fetch_game_odds(sport_key, GAME_ODDS_MARKETS, BOOKS)
    return next((ev for ev in game_odds_data if ev.get("id") == event_id), None)


async def _build_one_pick(
    display: DisplayHelper,
    client: OddsAPIClient,
    sport: str,
    sport_key: str,
    events: List[Dict],
    entries: List[ThirdPartyPick],
) -> bool:
    """
    Interactively build, validate, and save a single pick.

    Args:
        display: DisplayHelper for selection prompts
        client: Odds API client
        sport: Sport shorthand (e.g. 'mlb')
        sport_key: Odds API sport key
        events: Upcoming events for the sport
        entries: Current pick list (appended to and saved on success)

    Returns:
        True if a pick was saved, False if cancelled or discarded
    """
    event = _select_event(display, events)
    if event is None:
        return False

    away_team = event.get("away_team", "")
    home_team = event.get("home_team", "")
    event_id = event["id"]

    market = display.select_from_list("Select Market", SPORT_MARKETS[sport])
    if market is None:
        return False

    entry: Dict = {
        "sport": sport,
        "game": f"{away_team}@{home_team}",
        "market": market,
        "event_id": event_id,
    }

    api_market = MARKET_MAP.get(market, market)
    odds_payload: Optional[Dict] = None

    if market in GAME_LEVEL_SHORTHANDS:
        odds_payload = await _get_game_odds_for_event(client, sport_key, event_id)

        if market == "moneyline":
            team = display.select_from_list("Select Team", [away_team, home_team])
            if team is None:
                return False
            entry["team"] = team

        elif market == "spread":
            team = display.select_from_list("Select Team", [away_team, home_team])
            if team is None:
                return False
            entry["team"] = team

            points = _collect_spread_points(odds_payload, team)
            line = display.select_line(f"{team} spread lines", points)
            if line is None:
                return False
            entry["line"] = line

        else:  # total
            direction = display.select_from_list("Over or Under", ["over", "under"])
            if direction is None:
                return False
            entry["direction"] = direction

            points = _collect_total_points(odds_payload, direction)
            line = display.select_line("Total lines", points)
            if line is None:
                return False
            entry["line"] = line

    else:
        # Player prop — fetch the single market so the cache file matches analyze
        console.print(f"[dim]Fetching {market} props (cached for today)...[/dim]")
        odds_payload = await client.fetch_event_odds(sport_key, event_id, api_market, BOOKS)

        players = _collect_prop_players(odds_payload, api_market) if odds_payload else []
        if players:
            _warn_duplicate_last_names(players)
            player = display.select_from_list("Select Player", players)
            if player is None:
                return False
        else:
            console.print(
                f"[yellow]No {market} props found for this game; "
                f"a free-typed name cannot be verified against the books.[/yellow]"
            )
            try:
                player = Prompt.ask("Player full name (or 'q' to cancel)").strip()
            except KeyboardInterrupt:
                return False
            if not player or player.lower() == 'q':
                return False
        entry["player"] = player

        direction = display.select_from_list("Over or Under", ["over", "under"])
        if direction is None:
            return False
        entry["direction"] = direction

        points = (
            _collect_prop_points(odds_payload, api_market, player, direction)
            if odds_payload
            else []
        )
        line = display.select_line(f"{player} {market} lines", points)
        if line is None:
            return False
        entry["line"] = line

    pick = ThirdPartyPick(**entry)

    # Dry-run: resolve against the cached odds payload
    book_odds: Dict[str, float] = {}
    if odds_payload:
        book_odds = extract_odds_for_pick(pick, api_market, odds_payload)

    if book_odds:
        resolved = ", ".join(f"{bk} {odds:+.0f}" for bk, odds in book_odds.items())
        console.print(f"[green]Resolves on: {resolved}[/green]")
    else:
        console.print(
            "[yellow]Warning: this pick does not resolve on any book right now.[/yellow]"
        )
        if not Confirm.ask("Save anyway?", default=False):
            return False

    # Duplicate check (field-equal, ignoring None fields)
    new_dump = pick.model_dump(exclude_none=True)
    if any(existing.model_dump(exclude_none=True) == new_dump for existing in entries):
        if not Confirm.ask("Duplicate pick exists - add anyway?", default=False):
            return False

    console.print("\n[bold]Pick entry:[/bold]")
    console.print(json.dumps(new_dump, indent=2))
    if not Confirm.ask("Save this pick?", default=True):
        return False

    entries.append(pick)
    _save_picks(entries)
    console.print(f"[green]Saved to {os.path.abspath(PICKS_FILE)}[/green]")
    return True


async def run_pick_builder(sport: Optional[str] = None) -> None:
    """
    Run the interactive pick builder against cached Odds API data.

    Builds/appends entries to data/third_party_picks.json by prompting for
    sport, game, market, player, and bet details, with every choice a
    typeable lookup over real Odds API values. No database required.

    Args:
        sport: Optional sport shorthand (e.g. 'mlb'); prompted if omitted
    """
    display = DisplayHelper()
    client = OddsAPIClient()

    entries: List[ThirdPartyPick] = load_picks()
    if entries:
        console.print(f"\n[bold]Existing picks ({len(entries)}):[/bold]")
        for p in entries:
            console.print(f"  [dim]-[/dim] {_format_pick_summary(p)}")
        if Confirm.ask("Clear existing picks before adding?", default=False):
            entries = []

    if sport is None:
        sport = display.select_from_list("Select Sport", list(SPORT_KEY_MAP.keys()))
        if sport is None:
            console.print("[dim]Cancelled.[/dim]")
            return
    sport = sport.lower()

    sport_key = SPORT_KEY_MAP.get(sport)
    if not sport_key:
        console.print(f"[red]Unknown sport '{sport}'.[/red]")
        return

    events = await client.fetch_events(sport_key)
    if not events:
        console.print(f"[yellow]No upcoming {sport} events.[/yellow]")
        return

    while True:
        await _build_one_pick(display, client, sport, sport_key, events, entries)

        try:
            if not Confirm.ask("Add another pick?", default=False):
                break
        except KeyboardInterrupt:
            break

    console.print("\n[green]Done adding picks.[/green]\n")
