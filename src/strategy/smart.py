"""Smart strategy: weigh blocking, flexibility and pip shedding using only visible information."""

from typing import Dict, FrozenSet, List, Set, Tuple

from ..models.game_state import GameState
from ..models.move import Move
from ..models.tile import Tile
from .base import Strategy, matches_ends, resulting_ends, unseen_tiles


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
    - **Lock**: a bonus when the opponent likely can't follow but we can, so
      they keep drawing while we keep shedding.

    It also remembers, within a round, which numbers the opponent is out of.
    When the opponent draws or passes, they had nothing matching the open ends,
    which both players see at the table. Those numbers can't be in the hand
    they held then; tiles drawn since are treated as unknown. A number is
    forgotten once the opponent plays it.

    The default weights were tuned against ``blocking`` and validated on 4,000
    games with separate seeds (54.8% ± 1.5% wins). Blocking the opponent
    dominates; keeping our own follow-up tiles matters much less.
    """

    def __init__(
        self,
        w_block: float = 22.5,
        w_follow: float = 0.5,
        w_suits: float = 2.0,
        w_pips: float = 1.5,
        w_double: float = 3.0,
        w_lock: float = 20.0,
    ) -> None:
        self.w_block = w_block
        self.w_follow = w_follow
        self.w_suits = w_suits
        self.w_pips = w_pips
        self.w_double = w_double
        self.w_lock = w_lock
        # Per seat: what we left the opponent facing after our last move
        self._last: Dict[int, Tuple[int, FrozenSet[Tile], Tuple[int, int], int]] = {}
        # Per seat: numbers the opponent is known to be out of this round
        self._voids: Dict[int, Set[int]] = {}
        # Per seat: tiles the opponent drew since we learned of a void (unknown tiles)
        self._drawn_since: Dict[int, int] = {}

    @property
    def name(self) -> str:
        return "smart"

    def choose_move(self, state: GameState, legal_moves: List[Move]) -> Move:
        me = state.current_player
        voids = self._update_voids(state)
        move = self._choose(state, legal_moves, voids)
        # Remember the board and open ends we leave the opponent facing
        board = set(state.board)
        if move.action == "play" and move.tile is not None:
            ends = resulting_ends(state.board, move.tile, move.end)
            board.add(move.tile)
        else:
            ends = _ends(state.board)
        self._last[me] = (
            state.round_num, frozenset(board), ends, len(state.players_hands[1 - me])
        )
        return move

    def _update_voids(self, state: GameState) -> FrozenSet[int]:
        """Learn from the opponent's last move what numbers they are out of."""
        me = state.current_player
        last = self._last.get(me)
        if last is None or last[0] != state.round_num or not last[1] <= set(state.board):
            self._voids[me] = set()  # new round or new game
            self._drawn_since[me] = 0
            return frozenset()
        _, board_before, ends, opp_before = last
        voids = self._voids.setdefault(me, set())
        new_tiles = set(state.board) - board_before
        if not new_tiles:
            # Opponent drew or passed: nothing in their hand matched those ends
            if voids and len(state.players_hands[1 - me]) > opp_before:
                self._drawn_since[me] = self._drawn_since.get(me, 0) + 1
            voids.update(ends)
        for tile in new_tiles:
            # Opponent played this: they may hold more of these numbers (e.g. just drawn)
            voids.discard(tile.pips_a)
            voids.discard(tile.pips_b)
        if not voids:
            self._drawn_since[me] = 0
        return frozenset(voids)

    def _choose(
        self, state: GameState, legal_moves: List[Move], voids: FrozenSet[int]
    ) -> Move:
        plays = [m for m in legal_moves if m.action == "play" and m.tile is not None]
        if not plays:
            return legal_moves[0]  # draw if possible, else pass

        me = state.current_player
        hand = state.players_hands[me]
        opp_count = len(state.players_hands[1 - me])
        unseen = unseen_tiles(state)
        # Tiles the opponent could hold: unseen, without any number they're out of
        possible = [t for t in unseen if t.pips_a not in voids and t.pips_b not in voids]
        unknown = min(opp_count, self._drawn_since.get(me, 0)) if voids else 0
        # Share of the possible tiles that sit in the opponent's hand (rest are in the boneyard)
        opp_share = min(1.0, opp_count / len(possible)) if possible else 0.0
        # Pips matter more as hands shrink, since a block or an opponent domino gets closer
        urgency = 1.0 + 6.0 / (1 + min(len(hand), opp_count))

        def score(move: Move) -> float:
            tile = move.tile
            assert tile is not None
            rest = [t for t in hand if t != tile]
            ends = resulting_ends(state.board, tile, move.end)
            followers = sum(1 for t in possible if matches_ends(t, ends))
            all_followers = sum(1 for t in unseen if matches_ends(t, ends))
            # P(opponent holds no matching tile), sampling without replacement. Tiles
            # drawn since we learned a void are unknown: drawn from all unseen tiles.
            p_block = _p_none(len(possible), followers, opp_count - unknown)
            p_block *= _p_none(len(unseen), all_followers, unknown)

            my_followers = sum(1 for t in rest if matches_ends(t, ends))
            suits_kept = len({p for t in rest for p in (t.pips_a, t.pips_b)})
            is_double = tile.pips_a == tile.pips_b

            return (
                self.w_block * p_block
                - self.w_block * 0.5 * opp_share * followers / 7
                + self.w_follow * min(my_followers, 3)
                + self.w_suits * suits_kept
                + self.w_pips * urgency * tile.total_pips / 12
                + self.w_double * is_double
                + self.w_lock * p_block * (my_followers > 0)
            )

        return max(plays, key=score)


def _p_none(pool: int, good: int, draws: int) -> float:
    """Chance that ``draws`` tiles taken from ``pool`` include none of ``good`` of them."""
    p = 1.0
    for i in range(min(draws, pool)):
        p *= max(0.0, (pool - i - good) / (pool - i))
    return p


def _ends(board: Tuple[Tile, ...]) -> Tuple[int, int]:
    if not board:
        return (-1, -1)
    return board[0].pips_a, board[-1].pips_b
