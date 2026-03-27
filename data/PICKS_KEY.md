# Third-Party Picks Key

Add picks to `data/third_party_picks.json`. Dates are auto-assigned to today.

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
| `game`      | Yes      | Matchup as `AWAY@HOME` using team abbreviations  |
| `market`    | Yes      | Market shorthand (see Markets below)             |
| `player`    | Props    | Player full name (required for player prop bets) |
| `team`      | ML/Spread| Team name (required for moneyline and spread)    |
| `line`      | Props/Spread | The line value (e.g. 3.5, -6.5)             |
| `direction` | Props/Total  | `over` or `under`                            |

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
  {"sport": "nfl", "game": "KC@BUF", "market": "moneyline", "team": "Chiefs"},
  {"sport": "nhl", "game": "EDM@FLA", "market": "moneyline", "team": "Oilers"},
  {"sport": "ncaaf", "game": "BAMA@UGA", "market": "spread", "team": "Alabama", "line": 3.5}
]
```
