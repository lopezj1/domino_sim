"""Strategy base class for player decision logic."""

from abc import ABC, abstractmethod
from typing import FrozenSet, List, Tuple

from ..models.game_state import GameState
from ..models.move import Move
from ..models.tile import Tile

ALL_TILES: FrozenSet[Tile] = frozenset(Tile(a, b) for a in range(7) for b in range(a, 7))


# --- Helpers for strategies. They use only what a real player can see. ---


def unseen_tiles(state: GameState) -> FrozenSet[Tile]:
    """Tiles the current player can't see: in the opponent's hand or the boneyard."""
    return ALL_TILES - set(state.players_hands[state.current_player]) - set(state.board)


def resulting_ends(board: Tuple[Tile, ...], tile: Tile) -> Tuple[int, int]:
    """Open ends after playing ``tile``, placed the same way the game engine places it."""
    if not board:
        return tile.pips_a, tile.pips_b
    left, right = board[0].pips_a, board[-1].pips_b
    if tile.pips_a == right:
        return left, tile.pips_b
    if tile.pips_b == right:
        return left, tile.pips_a
    if tile.pips_a == left:
        return tile.pips_b, right
    return tile.pips_a, right


def matches_ends(tile: Tile, ends: Tuple[int, int]) -> bool:
    """Whether ``tile`` could be played on either of ``ends``."""
    return tile.pips_a in ends or tile.pips_b in ends


class Strategy(ABC):
    """
    Abstract base class for player strategies.
    
    Strategies are reproducible: the same state (and, for stochastic or
    stateful strategies, the same seed and history) gives the same move.

    Strategies must only use information a real player has: their own hand,
    the board, and how many tiles the opponent and the boneyard hold. The
    state also contains the opponent's hand (the engine needs it), but
    reading it is cheating. Use ``unseen_tiles`` instead.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Strategy name (e.g., 'greedy', 'random')."""
        pass
    
    @abstractmethod
    def choose_move(self, state: GameState, legal_moves: List[Move]) -> Move:
        """
        Choose a move given game state and legal options.
        
        Args:
            state: Current game state (observable information only)
            legal_moves: List of legal moves available
        
        Returns:
            One of the legal_moves
        
        Invariant: Returned move must be in legal_moves
        Invariant: reproducible given the same seed and history
        """
        pass
