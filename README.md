# Domino Simulation

Simulates two-player draw dominoes between pluggable strategies and compares them
with Monte Carlo runs. Results are reproducible: the same seed always gives the same game.

## Quick start

```bash
uv sync                    # or: pip install -e .
uv run streamlit run app.py
```

The app has three tabs:

- **Single game**: play one game, see the score by round and the full event trace.
- **Monte Carlo**: run N games (seats alternate) and get win rates and the mean
  score margin with a 95% confidence interval.
- **Convergence**: many independent runs of the cumulative win rate, showing how
  the estimate narrows as more games are played.

## Static web version (Cloudflare Pages)

The same app can run entirely in the visitor's browser with
[stlite](https://github.com/whitphx/stlite) (Streamlit on Pyodide/WebAssembly),
so it can be hosted as static files with no server:

```bash
python scripts/build_web.py        # writes dist/ (standard library only)
python -m http.server -d dist      # preview at http://localhost:8000
```

The first load downloads the Python runtime (about 10–15 s). Simulations then run
about 2–3× slower than native Python, so the browser version starts with smaller defaults.

### Deploy on Cloudflare Pages

1. In the Cloudflare dashboard, go to **Workers & Pages → Create → Pages → Connect to Git**
   and pick this repository.
2. Build settings:
   - Framework preset: **None**
   - Build command: `python3 scripts/build_web.py`
   - Build output directory: `dist`
   - Environment variable: `SKIP_DEPENDENCY_INSTALL` = `1` (the build needs no packages)
3. Save and deploy. Every push to `main` redeploys, and pull requests get preview URLs.
4. For a custom domain: open the Pages project, go to **Custom domains → Set up a custom domain**.

Or deploy from your machine: `python3 scripts/build_web.py && npx wrangler pages deploy dist`.

## Rules

- Double-six set (28 tiles), 7 tiles each, 14 in the boneyard.
- Play a tile matching either end of the line. If it fits both ends, you choose
  which. With no match, draw one tile (which ends your turn). If the boneyard
  is empty, pass.
- A round ends when a player plays their last tile, or when both players pass in a row.
- The player with fewer pips left wins the round and scores the opponent's pips.
  A tie scores nothing.
- Every round is reshuffled and re-dealt, and the leading player alternates.
  The first to 100 points wins.

## Strategies

| Name | Behaviour |
|------|-----------|
| `greedy` | Plays the highest-pip tile to shed points |
| `random` | Picks uniformly at random from legal moves |
| `blocking` | Plays the tile that leaves the fewest unseen tiles able to follow |
| `smart` | Estimates the chance the opponent is blocked, remembering what they've drawn or passed on, and weighs that against shedding pips and clearing doubles |

No strategy reads the opponent's hand; a test enforces it. They see what a real
player sees: their own hand, the board, and how many tiles the opponent and the
boneyard hold.

Results over 1,000 games each (seed 42):

| Matchup | Win rate (first named) | Mean score margin | 95% CI |
|---------|-----------------------:|------------------:|-------:|
| greedy vs random | 67.2% | +22.0 | [+18.6, +25.4] |
| greedy vs blocking | 18.0% | −47.2 | [−50.4, −44.0] |
| blocking vs random | 87.5% | +58.9 | [+55.8, +61.9] |
| smart vs blocking | 57.1% | +9.6 | [+5.7, +13.5] |
| smart vs greedy | 86.3% | +53.8 | [+50.9, +56.7] |
| smart vs random | 92.6% | +67.9 | [+65.1, +70.6] |

To add a strategy, subclass `src.strategy.base.Strategy` (implement `name` and
`choose_move`) and register it in `src/strategy/__init__.py`. Use the helpers in
`base.py` (`unseen_tiles`, `resulting_ends`) instead of the opponent's hand.

## Using the engine from Python

```python
from src.strategy import make_strategy
from src.simulation.runner import GameRunner
from src.aggregation.monte_carlo import MonteCarloRunner

outcome = GameRunner(make_strategy("greedy"), make_strategy("random", seed=1), seed=123).run()
print(outcome.winner, outcome.score_differential, outcome.turns)

result = MonteCarloRunner(make_strategy("blocking"), make_strategy("random"), num_runs=1000).run()
print(f"{result.win_rate_a:.1%}  [{result.ci_lower:+.1f}, {result.ci_upper:+.1f}]")
```

The scripts in `examples/` save matplotlib versions of the convergence plot
(`uv sync --extra plot` first).

## Layout

```
app.py                  Streamlit UI (server or in-browser)
scripts/build_web.py    builds the static stlite site into dist/
src/
  models/               Tile, Move, GameState, Event, GameOutcome, MonteCarloResult
  engine/               tile set, shuffling, dealing, rules, seeded RNG
  strategy/             Strategy base class, the strategies and the registry
  simulation/           Game loop (Game) and GameRunner
  aggregation/          MonteCarloRunner: batch comparisons, convergence paths, plots
tests/                  unit and integration tests
examples/               matplotlib plotting scripts
```

## Development

```bash
uv run pytest           # tests
uv run ruff check .     # lint
uv run ruff format .    # format
uv run mypy src         # type check
```

## License

MIT
