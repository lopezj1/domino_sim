"""Smart strategy: weigh blocking, flexibility and pip shedding using only visible information."""

from typing import List, Tuple

from ..models.game_state import GameState
from ..models.move import Move
from ..models.tile import Tile
from .base import Strategy

ALL_TILES = frozenset(Tile(a, b) for a in range(7) for b in range(a, 7))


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


def _matches(tile: Tile, ends: Tuple[int, int]) -> bool:
    return tile.pips_a in ends or tile.pips_b in ends


class SmartStrategy(Strategy):
    """
    Scores each legal play and picks the best. It only uses what a real player
    can see: its own hand, the board, and how many tiles the opponent and the
    boneyard hold. The opponent's hand is never read.

    For each candidate tile it estimates, after the tile is placed:
    - **Blocking**: the chance the opponent can't follow. The tiles the
      opponent might hold are the unseen ones (not in our hand or on the board).
      Fewer unseen tiles matching the new ends means a likelier block.
    - **Flexibility**: how many of our remaining tiles can follow on the new
      ends, and how many distinct suits we keep, so we don't block ourselves.
    - **Pip shedding**: heavy tiles are a liability if the round blocks, more
      so as hands get small.
    - **Doubles**: they only match one suit, so get rid of them while it's easy.

    The default weights were tuned against ``blocking`` by coordinate search
    and checked on separate seeds. Blocking the opponent dominates; keeping
    our own follow-up tiles matters much less.
    """

    def __init__(
        self,
        w_block: float = 22.5,
        w_follow: float = 0.5,
        w_suits: float = 0.5,
        w_pips: float = 0.6,
        w_double: float = 3.0,
    ) -> None:
        self.w_block = w_block
        self.w_follow = w_follow
        self.w_suits = w_suits
        self.w_pips = w_pips
        self.w_double = w_double

    @property
    def name(self) -> str:
        return "smart"

    def choose_move(self, state: GameState, legal_moves: List[Move]) -> Move:
        plays = [m for m in legal_moves if m.action == "play" and m.tile is not None]
        if not plays:
            return legal_moves[0]  # draw if possible, else pass

        me = state.current_player
        hand = state.players_hands[me]
        opp_count = len(state.players_hands[1 - me])
        unseen = ALL_TILES - set(hand) - set(state.board)
        # Share of the unseen tiles that sit in the opponent's hand (rest are in the boneyard)
        opp_share = opp_count / len(unseen) if unseen else 0.0
        # Pips matter more as hands shrink, since a block or an opponent domino gets closer
        urgency = 1.0 + 6.0 / (1 + min(len(hand), opp_count))

        def score(move: Move) -> float:
            tile = move.tile
            assert tile is not None
            rest = [t for t in hand if t != tile]
            ends = resulting_ends(state.board, tile)
            unseen_followers = sum(1 for t in unseen if _matches(t, ends))
            # P(opponent holds none of the matching unseen tiles), sampling without replacement
            p_block = 1.0
            for i in range(opp_count):
                remaining = len(unseen) - i
                if remaining <= 0:
                    break
                p_block *= max(0.0, (remaining - unseen_followers) / remaining)

            my_followers = sum(1 for t in rest if _matches(t, ends))
            suits_kept = len({p for t in rest for p in (t.pips_a, t.pips_b)})
            is_double = tile.pips_a == tile.pips_b

            return (
                self.w_block * p_block
                - self.w_block * 0.5 * opp_share * unseen_followers / 7
                + self.w_follow * min(my_followers, 3)
                + self.w_suits * suits_kept
                + self.w_pips * urgency * tile.total_pips / 12
                + self.w_double * is_double
            )

        return max(plays, key=score)
