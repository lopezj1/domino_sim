"""Random strategy: choose uniformly at random from legal moves."""

from typing import List

from .base import Strategy
from ..models.game_state import GameState
from ..models.move import Move
from ..engine.rng import SeededRNG


class RandomStrategy(Strategy):
    """
    Random strategy: pick uniformly at random from legal moves.

    A baseline with no skill. Draws from a seeded RNG, so a run is
    reproducible given the same seed and the same sequence of calls.
    """
    
    def __init__(self, rng: SeededRNG):
        """
        Initialize with seeded RNG.
        
        Args:
            rng: Seeded random number generator
        """
        self.rng = rng
    
    @property
    def name(self) -> str:
        """Strategy identifier."""
        return "random"
    
    def choose_move(self, state: GameState, legal_moves: List[Move]) -> Move:
        """
        Choose move uniformly at random from legal options.
        
        Deterministic: same RNG state → same move
        """
        return self.rng.choice(legal_moves)
