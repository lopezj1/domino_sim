"""GameRunner: runs a single game between two strategies."""

from .game import Game
from ..models.result import GameOutcome
from ..strategy.base import Strategy


class GameRunner:
    """Run one complete game (all rounds) for a pair of strategies and a seed."""

    def __init__(
        self,
        player_0_strategy: Strategy,
        player_1_strategy: Strategy,
        seed: int,
    ):
        self.player_0_strategy = player_0_strategy
        self.player_1_strategy = player_1_strategy
        self.seed = seed

    def run(self) -> GameOutcome:
        """Play the game to completion and return its outcome."""
        return Game(self.player_0_strategy, self.player_1_strategy, self.seed).play_game()
