"""Blocking strategy: leave the opponent as few ways to follow as possible."""

from typing import List

from ..models.game_state import GameState
from ..models.move import Move
from .base import Strategy, matches_ends, resulting_ends, unseen_tiles


class BlockingStrategy(Strategy):
    """
    Play the tile that leaves the fewest unseen tiles able to follow.

    The opponent's hand is hidden, so the strategy counts the tiles it can't
    see (in the opponent's hand or the boneyard) that would match the open
    ends after each candidate play, and picks the play with the fewest. Ties
    go to the heavier tile, to shed pips.

    Draws if it can't play, and passes if it can't draw either.
    """

    @property
    def name(self) -> str:
        return "blocking"

    def choose_move(self, state: GameState, legal_moves: List[Move]) -> Move:
        plays = [m for m in legal_moves if m.action == "play" and m.tile is not None]
        if not plays:
            return legal_moves[0]  # draw if possible, else pass

        unseen = unseen_tiles(state)

        def key(move: Move) -> tuple[int, int]:
            assert move.tile is not None
            ends = resulting_ends(state.board, move.tile, move.end)
            followers = sum(1 for t in unseen if matches_ends(t, ends))
            return (-followers, move.tile.total_pips)

        return max(plays, key=key)
