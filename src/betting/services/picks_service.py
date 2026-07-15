# Purpose: Orchestration for third-party picks resolution

import json
import os
from typing import List, Dict, Optional
from rich.console import Console

from ..config.settings import settings
from ..domain.models.pick import ThirdPartyPick, ResolvedPick
from ..domain.market_mapping import (
    MARKET_MAP,
    GAME_LEVEL_MARKETS,
    MARKET_DISPLAY_SHORT,
    SPORT_KEY_MAP,
)
from ..domain.team_mapping import match_game_to_event
from ..infrastructure.api.odds_api_client import OddsAPIClient
from ..utils.odds_converter import american_to_decimal, calculate_kelly_criterion

PICKS_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "data", "third_party_picks.json"
)

BOOKS = ["draftkings", "fanduel", "caesars", "betmgm"]

# Always fetch all game-level markets so the daily cache file is shared
# between 'pick' and 'analyze' regardless of which markets picks need.
GAME_ODDS_MARKETS = "h2h,spreads,totals"

console = Console()


def load_picks() -> List[ThirdPartyPick]:
    """Load third-party picks from JSON file."""
    path = os.path.abspath(PICKS_FILE)
    if not os.path.exists(path):
        return []
    with open(path, "r") as f:
        raw = json.load(f)
    return [ThirdPartyPick(**p) for p in raw]


def _build_display_label(pick: ThirdPartyPick, api_market: str) -> str:
    """Build a short display label for a pick."""
    short = MARKET_DISPLAY_SHORT.get(api_market, api_market)
    parts = []

    if pick.player:
        # Use last name only
        last_name = pick.player.split()[-1] if " " in pick.player else pick.player
        parts.append(last_name)

    if pick.team and api_market in ("h2h", "spreads"):
        parts.append(pick.team)

    if pick.direction:
        parts.append("O" if pick.direction.lower() == "over" else "U")

    if pick.line is not None:
        parts.append(str(pick.line))

    parts.append(short)
    return " ".join(parts)


def extract_odds_for_pick(
    pick: ThirdPartyPick,
    api_market: str,
    event_odds_data: Dict,
) -> Dict[str, float]:
    """
    Extract per-book American odds for a specific pick from raw API response.

    Returns:
        Dict of bookmaker_key -> american odds
    """
    book_odds: Dict[str, float] = {}

    for bookmaker in event_odds_data.get("bookmakers", []):
        bk_key = bookmaker["key"]
        if bk_key not in BOOKS:
            continue

        for market in bookmaker.get("markets", []):
            if market["key"] != api_market:
                continue

            for outcome in market.get("outcomes", []):
                if _outcome_matches(pick, api_market, outcome, event_odds_data):
                    book_odds[bk_key] = outcome["price"]
                    break

    return book_odds


def _outcome_matches(
    pick: ThirdPartyPick,
    api_market: str,
    outcome: Dict,
    event_data: Dict,
) -> bool:
    """Check if an outcome matches the pick."""
    name = outcome.get("name", "")
    desc = outcome.get("description", "")
    point = outcome.get("point")

    # Moneyline: match team name
    if api_market == "h2h":
        if pick.team:
            team_lower = pick.team.lower()
            if team_lower in name.lower():
                return True
        return False

    # Spread: match team + line
    if api_market == "spreads":
        if pick.team and pick.team.lower() in name.lower():
            if pick.line is not None and point is not None:
                return float(point) == pick.line
            return True
        return False

    # Totals: match direction
    if api_market == "totals":
        if pick.direction:
            direction_match = (
                (pick.direction.lower() == "over" and name.lower() == "over")
                or (pick.direction.lower() == "under" and name.lower() == "under")
            )
            if direction_match and pick.line is not None and point is not None:
                return float(point) == pick.line
            return direction_match
        return False

    # Player props: match player name + direction
    if pick.player:
        player_last = pick.player.split()[-1].lower() if " " in pick.player else pick.player.lower()
        # description field holds the player name for player props
        match_name = desc.lower() if desc else name.lower()
        if player_last not in match_name:
            # Some APIs put player name in 'description', others in outcome name
            if player_last not in name.lower():
                return False

        if pick.direction:
            if pick.direction.lower() == "over" and name.lower() != "over":
                return False
            if pick.direction.lower() == "under" and name.lower() != "under":
                return False

        if pick.line is not None and point is not None:
            return float(point) == pick.line

        return True

    return False


async def resolve_picks(
    picks: List[ThirdPartyPick],
    api_client: OddsAPIClient,
    win_prob: float = 0.60,
    kelly_fraction: float = 0.25,
    bankroll: float = 1000.0,
    book_bankrolls: Dict[str, float] = None,
) -> List[ResolvedPick]:
    """
    Resolve picks against Odds API: fetch odds, compute Kelly, return ResolvedPick list.
    """
    if not picks:
        return []

    # Group picks by sport
    sport_picks: Dict[str, List[ThirdPartyPick]] = {}
    for p in picks:
        sport_picks.setdefault(p.sport.lower(), []).append(p)

    resolved: List[ResolvedPick] = []

    for sport, sport_pick_list in sport_picks.items():
        sport_key = SPORT_KEY_MAP.get(sport)
        if not sport_key:
            console.print(f"[yellow]Unknown sport '{sport}', skipping.[/yellow]")
            continue

        # Fetch events (FREE)
        events = await api_client.fetch_events(sport_key)
        if not events:
            console.print(f"[yellow]No events found for {sport}.[/yellow]")
            continue

        # Determine which game-level markets we need
        game_markets_needed = set()
        prop_picks: List[ThirdPartyPick] = []

        for p in sport_pick_list:
            api_market = MARKET_MAP.get(p.market.lower(), p.market)
            if api_market in GAME_LEVEL_MARKETS:
                game_markets_needed.add(api_market)
            else:
                prop_picks.append(p)

        # Fetch game-level odds in one call if needed
        game_odds_data: List[Dict] = []
        if game_markets_needed:
            game_odds_data = await api_client.fetch_game_odds(sport_key, GAME_ODDS_MARKETS, BOOKS)

        # Build event_id -> odds_data lookup from game-level fetch
        event_odds_map: Dict[str, Dict] = {}
        for ev in game_odds_data:
            event_odds_map[ev["id"]] = ev

        # Resolve each pick
        for p in sport_pick_list:
            api_market = MARKET_MAP.get(p.market.lower(), p.market)

            # Prefer direct event_id match, fall back to game-string matching
            event = None
            if p.event_id:
                event = next((ev for ev in events if ev.get("id") == p.event_id), None)
            if not event:
                event = match_game_to_event(p.game, sport, events)

            if not event:
                console.print(f"[yellow]Could not match game '{p.game}' for {sport}.[/yellow]")
                continue

            event_id = event["id"]
            home_team = event.get("home_team", "")
            away_team = event.get("away_team", "")

            # Get odds data
            if api_market in GAME_LEVEL_MARKETS:
                odds_data = event_odds_map.get(event_id)
            else:
                # Player prop — fetch per event+market
                odds_data = await api_client.fetch_event_odds(
                    sport_key, event_id, api_market, BOOKS
                )

            if not odds_data:
                console.print(
                    f"[yellow]No odds data for {p.game} / {api_market}.[/yellow]"
                )
                continue

            book_odds = extract_odds_for_pick(p, api_market, odds_data)
            if not book_odds:
                console.print(
                    f"[yellow]No matching odds for pick: {p.game} {p.market}.[/yellow]"
                )
                continue

            # Compute Kelly + bet size per book
            book_kelly: Dict[str, float] = {}
            book_bet: Dict[str, float] = {}

            for bk, american in book_odds.items():
                dec = american_to_decimal(american)
                kelly_pct = calculate_kelly_criterion(win_prob, dec, kelly_fraction)
                bk_bankroll = book_bankrolls.get(bk, bankroll) if book_bankrolls else bankroll
                book_kelly[bk] = kelly_pct * 100
                book_bet[bk] = kelly_pct * bk_bankroll

            display_label = _build_display_label(p, api_market)

            resolved.append(
                ResolvedPick(
                    pick=p,
                    event_id=event_id,
                    home_team=home_team,
                    away_team=away_team,
                    display_label=display_label,
                    book_odds=book_odds,
                    book_kelly_pct=book_kelly,
                    book_bet_size=book_bet,
                )
            )

    return resolved
