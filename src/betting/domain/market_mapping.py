# Purpose: Constants mapping user shorthand to Odds API market keys

# User shorthand -> Odds API market key
MARKET_MAP = {
    "moneyline": "h2h",
    "spread": "spreads",
    "total": "totals",
    "points": "player_points",
    "rebounds": "player_rebounds",
    "assists": "player_assists",
    "pra": "player_points_rebounds_assists",
    "pts+reb": "player_points_rebounds",
    "pts+ast": "player_points_assists",
    "reb+ast": "player_rebounds_assists",
    "threes": "player_threes",
    "blocks": "player_blocks",
    "steals": "player_steals",
    "turnovers": "player_turnovers",
    "strikeouts": "pitcher_strikeouts",
    "hits_allowed": "pitcher_hits_allowed",
    "walks": "pitcher_walks",
    "earned_runs": "pitcher_earned_runs",
    "outs": "pitcher_outs",
    "batter_hits": "batter_hits",
    "batter_runs": "batter_runs_scored",
    "batter_rbis": "batter_rbis",
    "batter_bases": "batter_total_bases",
    "batter_strikeouts": "batter_strikeouts",
    "batter_walks": "batter_walks",
    "batter_stolen_bases": "batter_stolen_bases",
    "batter_home_runs": "batter_home_runs",
}

# Markets fetched via /v4/sports/{sport}/odds/ (game-level)
GAME_LEVEL_MARKETS = {"h2h", "spreads", "totals"}

# Odds API market key -> short display label
MARKET_DISPLAY_SHORT = {
    "h2h": "ML",
    "spreads": "SPR",
    "totals": "TOT",
    "player_points": "PTS",
    "player_rebounds": "REB",
    "player_assists": "AST",
    "player_points_rebounds_assists": "PRA",
    "player_points_rebounds": "P+R",
    "player_points_assists": "P+A",
    "player_rebounds_assists": "R+A",
    "player_threes": "3PT",
    "player_blocks": "BLK",
    "player_steals": "STL",
    "player_turnovers": "TO",
    "pitcher_strikeouts": "K",
    "pitcher_hits_allowed": "HA",
    "pitcher_walks": "BB",
    "pitcher_earned_runs": "ER",
    "pitcher_outs": "OUT",
    "batter_hits": "H",
    "batter_runs_scored": "R",
    "batter_rbis": "RBI",
    "batter_total_bases": "TB",
    "batter_strikeouts": "SO",
    "batter_walks": "BW",
    "batter_stolen_bases": "SB",
    "batter_home_runs": "HR",
}

# User sport shorthand -> Odds API sport key
SPORT_KEY_MAP = {
    "mlb": "baseball_mlb",
    "nba": "basketball_nba",
    "nfl": "americanfootball_nfl",
    "nhl": "icehockey_nhl",
    "ncaab": "basketball_ncaab",
    "ncaaf": "americanfootball_ncaaf",
}
