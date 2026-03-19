# Purpose: Team abbreviation mappings and game-to-event matching

from typing import List, Optional, Tuple

MLB_TEAMS = {
    "ARI": "Arizona Diamondbacks",
    "ATL": "Atlanta Braves",
    "BAL": "Baltimore Orioles",
    "BOS": "Boston Red Sox",
    "CHC": "Chicago Cubs",
    "CHW": "Chicago White Sox",
    "CIN": "Cincinnati Reds",
    "CLE": "Cleveland Guardians",
    "COL": "Colorado Rockies",
    "DET": "Detroit Tigers",
    "HOU": "Houston Astros",
    "KC": "Kansas City Royals",
    "LAA": "Los Angeles Angels",
    "LAD": "Los Angeles Dodgers",
    "MIA": "Miami Marlins",
    "MIL": "Milwaukee Brewers",
    "MIN": "Minnesota Twins",
    "NYM": "New York Mets",
    "NYY": "New York Yankees",
    "OAK": "Oakland Athletics",
    "PHI": "Philadelphia Phillies",
    "PIT": "Pittsburgh Pirates",
    "SD": "San Diego Padres",
    "SF": "San Francisco Giants",
    "SEA": "Seattle Mariners",
    "STL": "St. Louis Cardinals",
    "TB": "Tampa Bay Rays",
    "TEX": "Texas Rangers",
    "TOR": "Toronto Blue Jays",
    "WSH": "Washington Nationals",
}

NBA_TEAMS = {
    "ATL": "Atlanta Hawks",
    "BOS": "Boston Celtics",
    "BKN": "Brooklyn Nets",
    "CHA": "Charlotte Hornets",
    "CHI": "Chicago Bulls",
    "CLE": "Cleveland Cavaliers",
    "DAL": "Dallas Mavericks",
    "DEN": "Denver Nuggets",
    "DET": "Detroit Pistons",
    "GS": "Golden State Warriors",
    "GSW": "Golden State Warriors",
    "HOU": "Houston Rockets",
    "IND": "Indiana Pacers",
    "LAC": "Los Angeles Clippers",
    "LAL": "Los Angeles Lakers",
    "MEM": "Memphis Grizzlies",
    "MIA": "Miami Heat",
    "MIL": "Milwaukee Bucks",
    "MIN": "Minnesota Timberwolves",
    "NO": "New Orleans Pelicans",
    "NOP": "New Orleans Pelicans",
    "NY": "New York Knicks",
    "NYK": "New York Knicks",
    "OKC": "Oklahoma City Thunder",
    "ORL": "Orlando Magic",
    "PHI": "Philadelphia 76ers",
    "PHX": "Phoenix Suns",
    "POR": "Portland Trail Blazers",
    "SAC": "Sacramento Kings",
    "SA": "San Antonio Spurs",
    "SAS": "San Antonio Spurs",
    "TOR": "Toronto Raptors",
    "UTA": "Utah Jazz",
    "WAS": "Washington Wizards",
}

SPORT_TEAM_MAPS = {
    "mlb": MLB_TEAMS,
    "nba": NBA_TEAMS,
}


def _resolve_team_name(abbr: str, sport: str) -> str:
    """Resolve a team abbreviation to a full Odds API team name."""
    team_map = SPORT_TEAM_MAPS.get(sport, {})
    return team_map.get(abbr.upper(), abbr)


def _parse_game_string(game_str: str) -> Tuple[str, str]:
    """Parse 'AWAY@HOME' into (away, home) abbreviations."""
    parts = game_str.split("@")
    if len(parts) != 2:
        return game_str, game_str
    return parts[0].strip(), parts[1].strip()


def match_game_to_event(game_str: str, sport: str, events: List[dict]) -> Optional[dict]:
    """
    Match a 'AWAY@HOME' game string to an Odds API event.

    Args:
        game_str: e.g. 'CLE@CIN'
        sport: e.g. 'mlb'
        events: list of event dicts from the Odds API

    Returns:
        Matching event dict or None
    """
    away_abbr, home_abbr = _parse_game_string(game_str)
    away_full = _resolve_team_name(away_abbr, sport).lower()
    home_full = _resolve_team_name(home_abbr, sport).lower()

    for event in events:
        event_home = event.get("home_team", "").lower()
        event_away = event.get("away_team", "").lower()

        if home_full in event_home and away_full in event_away:
            return event

    # Fallback: partial match on abbreviations
    for event in events:
        event_home = event.get("home_team", "").lower()
        event_away = event.get("away_team", "").lower()
        if (away_abbr.lower() in event_away and home_abbr.lower() in event_home):
            return event

    return None
