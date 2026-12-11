"""Strategy registry: look up strategies by name."""

from typing import Callable, Dict

from ..engine.rng import SeededRNG
from .base import Strategy
from .blocking import BlockingStrategy
from .greedy import GreedyStrategy
from .random import RandomStrategy
from .smart import SmartStrategy

STRATEGY_DESCRIPTIONS: Dict[str, str] = {
    "greedy": "Plays the highest-pip tile to shed points",
    "random": "Picks uniformly at random from legal moves",
    "blocking": "Leaves ends that the fewest unseen tiles can match",
    "smart": "Estimates the odds the opponent is blocked, remembering what they've "
    "drawn or passed on, and weighs that against shedding pips and clearing doubles",
}

_FACTORIES: Dict[str, Callable[[int], Strategy]] = {
    "greedy": lambda seed: GreedyStrategy(),
    "random": lambda seed: RandomStrategy(SeededRNG(seed)),
    "blocking": lambda seed: BlockingStrategy(),
    "smart": lambda seed: SmartStrategy(),
}


def make_strategy(name: str, seed: int = 42) -> Strategy:
    """Create a strategy by name. ``seed`` is used by stochastic strategies."""
    try:
        return _FACTORIES[name.lower()](seed)
    except KeyError:
        raise ValueError(
            f"Unknown strategy: {name}. Available: {', '.join(_FACTORIES)}"
        ) from None
