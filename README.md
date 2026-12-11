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

## Rules

- Double-six set (28 tiles), 7 tiles each, 14 in the boneyard.
- Play a tile matching either end of the line. With no match, draw one tile
  (which ends your turn). If the boneyard is empty, pass.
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
| `blocking` | Prefers tiles that leave the opponent unable to play |

Results over 1,000 games each (seed 42):

| Matchup | Win rate (first named) | Mean score margin | 95% CI |
|---------|-----------------------:|------------------:|-------:|
| greedy vs random | 68.5% | +23.7 | [+20.2, +27.2] |
| greedy vs blocking | 24.1% | −34.1 | [−37.3, −30.9] |
| blocking vs random | 82.4% | +46.5 | [+43.3, +49.6] |

To add a strategy, subclass `src.strategy.base.Strategy` (implement `name` and
`choose_move`) and register it in `src/strategy/__init__.py`.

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
app.py                  Streamlit UI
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
