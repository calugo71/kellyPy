# kellyPy

Kelly Criterion sports betting analyzer for MLB and NBA. Calculates optimal bet sizing based on expected value.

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
kelly-betting analyze --bankroll 5000
kelly-betting analyze --kelly-fraction 0.25
kelly-betting analyze --min-ev 2.0
kelly-betting analyze -m draftkings,fanduel

# Track bets interactively
kelly-betting track
kelly-betting track --sport nba --bankroll 5000

# Settle pending bets
kelly-betting settle

# View bet history
kelly-betting history
kelly-betting history --days 7
kelly-betting history --result won

# View performance statistics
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

## Architecture

```
src/betting/
├── cli/commands.py          # CLI interface
├── config/settings.py       # Environment configuration
├── domain/
│   ├── kelly_calculator.py  # Kelly Criterion logic
│   └── models/              # Data models
├── infrastructure/
│   ├── api/                 # The Odds API client
│   └── database/            # PostgreSQL repositories
├── services/
│   └── analysis_service.py  # Orchestration layer
└── utils/
    ├── display.py           # Rich terminal output
    └── odds_converter.py    # Odds math utilities
```
