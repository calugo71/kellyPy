# kellyPy

Kelly Criterion sports betting analyzer for MLB, NBA, NFL, NHL, and NCAAF. Tracks per-book bankrolls (DraftKings, FanDuel, BetMGM, Caesars) with deposits, withdrawals, and bet results. Calculates optimal bet sizing based on each book's actual balance.

## Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install
pip install -e .

# Copy environment template and add your keys
cp .env.example .env

# Initialize database (requires PostgreSQL running)
kelly-betting init-db
```

## Commands

```bash
# Analyze games for positive EV opportunities
kelly-betting analyze
kelly-betting analyze --sport nba
kelly-betting analyze --sport mlb
kelly-betting analyze --sport nfl
kelly-betting analyze --sport nhl
kelly-betting analyze --sport ncaaf
kelly-betting analyze --bankroll 5000
kelly-betting analyze --kelly-fraction 0.25
kelly-betting analyze --min-ev 2.0
kelly-betting analyze -m draftkings,fanduel

# Third-party picks are automatically included when data/third_party_picks.json exists
# They display as a separate grid below the main recommendations

# Interactively build third-party picks from real Odds API values (no database required)
kelly-betting pick
kelly-betting pick --sport mlb

# Manage book bankrolls (books: dk, fd, mg, cz)
kelly-betting deposit dk 500
kelly-betting deposit fd 500 --note "Initial deposit"
kelly-betting withdraw cz 100

# View per-book balances
kelly-betting balances

# Track bets interactively
kelly-betting track
kelly-betting track --sport nba --bankroll 5000

# Settle pending bets
kelly-betting settle

# View bet history
kelly-betting history
kelly-betting history --days 7
kelly-betting history --result won

# View financial dashboard (balances, record, ROI, yesterday's P/L)
kelly-betting stats

# Show help
kelly-betting --help
kelly-betting analyze --help
```

## Configuration

Environment variables (in `.env`):

| Variable | Description |
|----------|-------------|
| `ODDS_API_KEY` | API key from the-odds-api.com |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_NAME` | Database name (default: kelly_bets) |
| `DB_USER` | Database user (default: postgres) |
| `DB_HOST` | Database host (default: localhost) |
| `DB_PORT` | Database port (default: 5432) |
| `DEFAULT_BANKROLL` | Default bankroll amount |
| `DEFAULT_KELLY_FRACTION` | Kelly fraction 0-1 (default: 0.25) |
| `DEFAULT_MIN_EV` | Minimum EV % threshold (default: 1.0) |
| `THIRD_PARTY_WIN_PROB` | Win probability for third-party picks (default: 0.60) |

## Third-Party Picks

The recommended way to add picks is the interactive builder, which selects
real games, players, and lines from cached Odds API data and requires no
database:

```bash
kelly-betting pick
```

Alternatively, add picks from X/Discord by hand to `data/third_party_picks.json` (date auto-assigned to today; see `data/PICKS_KEY.md` for the full key):

```json
[
  {"sport": "mlb", "game": "CLE@CIN", "player": "Shane Bieber", "market": "strikeouts", "line": 3.5, "direction": "over"},
  {"sport": "nba", "game": "PHX@PHI", "player": "Joel Embiid", "market": "pra", "line": 40.5, "direction": "over"},
  {"sport": "nba", "game": "LAL@BOS", "market": "moneyline", "team": "Lakers"},
  {"sport": "nba", "game": "LAL@BOS", "market": "spread", "team": "Lakers", "line": -6.5}
]
```

Supported markets: `moneyline`, `spread`, `total`, `points`, `rebounds`, `assists`, `pra`, `threes`, `blocks`, `steals`, `strikeouts`, and more (see `market_mapping.py`).

When `analyze` runs, picks are resolved against all 4 books (DraftKings, FanDuel, Caesars, BetMGM) at a fixed 60% win probability. Kelly bet sizes are calculated using each book's actual balance (deposits - withdrawals + bet P/L). API responses are cached daily in `data/cache/` to conserve the free-tier quota.

## Architecture

```
src/betting/
├── cli/commands.py          # CLI interface
├── config/settings.py       # Environment configuration
├── domain/
│   ├── kelly_calculator.py  # Kelly Criterion logic
│   ├── market_mapping.py    # Market shorthand -> API key mappings
│   ├── team_mapping.py      # Team abbreviation resolution
│   └── models/              # Data models (bet, game, pick, stats, transaction)
├── infrastructure/
│   ├── api/
│   │   ├── odds_api_client.py  # The Odds API client
│   │   └── api_cache.py        # Daily file-based API cache
│   └── database/            # PostgreSQL repositories (bets, transactions, stats)
├── services/
│   ├── analysis_service.py  # Orchestration layer
│   ├── book_service.py      # Per-book bankroll management
│   └── picks_service.py     # Third-party picks resolution
└── utils/
    ├── display.py           # Rich terminal output
    └── odds_converter.py    # Odds math utilities
```
