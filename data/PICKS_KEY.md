# Third-Party Picks Key

Add picks to `data/third_party_picks.json`. Dates are auto-assigned to today.

## Recommended: `kelly-betting pick`

The easiest way to add picks is the interactive builder (no database required):

```bash
kelly-betting pick
kelly-betting pick --sport mlb
```

It prompts for sport, game, market, player, and line, where every choice is a
typeable lookup over real Odds API values (cached daily in `data/cache/`).
Entries it writes always use verbatim full team names and include `event_id`,
so they are guaranteed to resolve for every sport.

## Format

```json
[
  {"sport": "...", "game": "AWAY@HOME", "market": "...", "player": "...", "line": 0.0, "direction": "over/under"},
  {"sport": "...", "game": "AWAY@HOME", "market": "moneyline", "team": "..."},
  {"sport": "...", "game": "AWAY@HOME", "market": "spread", "team": "...", "line": -6.5}
]
```

## Fields

| Field       | Required | Description                                      |
|-------------|----------|--------------------------------------------------|
| `sport`     | Yes      | Sport code (see Sports below)                    |
| `game`      | Yes      | Matchup as `AWAY@HOME` (see Game Matching below) |
| `market`    | Yes      | Market shorthand (see Markets below)             |
| `player`    | Props    | Player full name (required for player prop bets) |
| `team`      | ML/Spread| Team name (required for moneyline and spread)    |
| `line`      | Props/Spread | The line value (e.g. 3.5, -6.5)             |
| `direction` | Props/Total  | `over` or `under`                            |
| `event_id`  | Optional | Odds API event id; when present, the pick is matched to the event directly (no game-string matching needed). Written automatically by `kelly-betting pick`. |

## Game Matching

Team abbreviations in `game` (e.g. `CLE@CIN`) are only resolved for `mlb` and
`nba`. For `nfl`, `nhl`, `ncaab`, and `ncaaf` there is no abbreviation map, so
hand-written picks must either use full team names as
`Away Name@Home Name` (e.g. `Kansas City Chiefs@Buffalo Bills`) or include an
`event_id`. The `pick` command handles this for you.

## Sports

| Code    | Sport              |
|---------|--------------------|
| `mlb`   | MLB Baseball       |
| `nba`   | NBA Basketball     |
| `nfl`   | NFL Football       |
| `nhl`   | NHL Hockey         |
| `ncaaf` | NCAA Football      |
| `ncaab` | NCAA Basketball    |

## Markets

### Game-Level

| Shorthand   | Description          |
|-------------|----------------------|
| `moneyline` | Moneyline (h2h)      |
| `spread`    | Point spread         |
| `total`     | Game total (O/U)     |

### NBA / NCAAB Player Props

| Shorthand  | Description                    |
|------------|--------------------------------|
| `points`   | Player points                  |
| `rebounds`  | Player rebounds               |
| `assists`   | Player assists                |
| `pra`       | Points + rebounds + assists   |
| `pts+reb`   | Points + rebounds             |
| `pts+ast`   | Points + assists              |
| `reb+ast`   | Rebounds + assists            |
| `threes`    | Three-pointers made           |
| `blocks`    | Blocks                        |
| `steals`    | Steals                        |
| `turnovers` | Turnovers                     |

### MLB Player Props — Pitching

| Shorthand      | Description          |
|----------------|----------------------|
| `strikeouts`   | Pitcher strikeouts   |
| `hits_allowed`  | Hits allowed        |
| `walks`         | Walks issued        |
| `earned_runs`   | Earned runs         |
| `outs`          | Pitcher outs        |

### MLB Player Props — Batting

| Shorthand           | Description        |
|---------------------|--------------------|
| `batter_hits`       | Hits               |
| `batter_runs`       | Runs scored        |
| `batter_rbis`       | RBIs               |
| `batter_bases`      | Total bases        |
| `batter_strikeouts` | Strikeouts         |
| `batter_walks`      | Walks              |
| `batter_stolen_bases`| Stolen bases      |
| `batter_home_runs`  | Home runs          |

## Examples

```json
[
  {"sport": "mlb", "game": "CLE@CIN", "player": "Shane Bieber", "market": "strikeouts", "line": 3.5, "direction": "over"},
  {"sport": "nba", "game": "PHX@PHI", "player": "Joel Embiid", "market": "pra", "line": 40.5, "direction": "over"},
  {"sport": "nba", "game": "LAL@BOS", "market": "moneyline", "team": "Lakers"},
  {"sport": "nba", "game": "LAL@BOS", "market": "spread", "team": "Lakers", "line": -6.5},
  {"sport": "nfl", "game": "Kansas City Chiefs@Buffalo Bills", "market": "moneyline", "team": "Chiefs"},
  {"sport": "nhl", "game": "Edmonton Oilers@Florida Panthers", "market": "moneyline", "team": "Oilers"},
  {"sport": "ncaaf", "game": "Alabama Crimson Tide@Georgia Bulldogs", "market": "spread", "team": "Alabama", "line": 3.5},
  {"sport": "nfl", "game": "Kansas City Chiefs@Buffalo Bills", "market": "total", "direction": "over", "line": 47.5, "event_id": "abc123def456"}
]
```

Note: `nfl`, `nhl`, and `ncaaf` examples use full team names because those
sports have no abbreviation map (see Game Matching above).
