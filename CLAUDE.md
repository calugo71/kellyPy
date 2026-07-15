# kellyPy — Kelly Criterion Sports Betting Analyzer

Analyzes MLB, NBA, NFL, NHL, and NCAAF odds for positive-EV bets using the Kelly Criterion. Tracks per-book bankrolls (DraftKings, FanDuel, BetMGM, Caesars) with deposits, withdrawals, and bet results in PostgreSQL. Bet sizing uses each book's actual balance.

## Environment
- Python 3.10+ (local `.venv` runs 3.14)
- Virtual environment via venv; install with `pip install -e .` (provides the `kelly-betting` console script)
- Dependencies in `requirements.txt` / `setup.py` (no pyproject.toml): pydantic v2, pydantic-settings, click, rich, aiohttp, psycopg2-binary
- Configuration via `.env` (see `.env.example`), loaded through pydantic-settings in `config/settings.py`
- Requires a running PostgreSQL instance for bankroll/bet tracking; `analyze` can run without the DB if a bankroll is passed explicitly

## Project Structure
```
src/betting/
├── cli/commands.py          # Click CLI (entry point: kelly-betting)
├── config/settings.py       # Environment configuration (pydantic-settings)
├── domain/
│   ├── kelly_calculator.py  # Kelly Criterion logic
│   ├── market_mapping.py    # Market shorthand -> API key mappings
│   ├── team_mapping.py      # Team abbreviation resolution
│   └── models/              # Pydantic models (bet, game, pick, stats, transaction)
├── infrastructure/
│   ├── api/                 # The Odds API client + daily file-based cache
│   └── database/            # PostgreSQL repositories (bets, transactions, stats)
├── services/                # analysis_service, book_service, picks_service
└── utils/                   # display.py (rich output), odds_converter.py
data/
├── third_party_picks.json   # Manually curated picks from X/Discord (see PICKS_KEY.md)
└── cache/                   # Daily API response cache (conserves free-tier quota)
```
There is no `tests/` directory yet; pytest is listed as an optional `dev` extra only.

## Code Style
- Follow PEP 8: snake_case for variables/functions, PascalCase for classes, UPPER_CASE for constants
- Every module starts with a `# PURPOSE: ...` comment describing the file
- Pydantic v2 `BaseModel` for all data models (not dataclasses)
- f-strings for string formatting (the `%s` in repository files are psycopg2 query parameters, not formatting)
- Google-style docstrings (`Args:` / `Returns:`) on public functions and classes
- Type hints use `typing.Optional`/`List`/`Dict` style; coverage is partial — match the surrounding file rather than retrofitting
- File paths currently use `os.path` (not pathlib); match existing usage

## Commands
```bash
kelly-betting analyze                # Find +EV bets (--sport, --bankroll, --kelly-fraction, --min-ev, -m books)
kelly-betting track                  # Interactively record bets
kelly-betting settle                 # Settle pending bets
kelly-betting history                # Bet history (--days, --result)
kelly-betting stats                  # Financial dashboard (balances, record, ROI)
kelly-betting record                 # Win/loss record
kelly-betting deposit dk 500         # Book bankroll management (books: dk, fd, mg, cz)
kelly-betting withdraw cz 100
kelly-betting balances               # Per-book balances
kelly-betting init-db                # Initialize PostgreSQL schema
```
Third-party picks in `data/third_party_picks.json` are automatically included by `analyze` at a fixed win probability (`THIRD_PARTY_WIN_PROB`, default 0.60).

See README.md for full command options and environment variable reference.
