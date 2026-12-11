"""No strategy may read the opponent's hand: that's hidden in a real game."""

import pytest

from src.models.game_state import GameState
from src.models.move import Move
from src.models.tile import Tile
from src.strategy import STRATEGY_DESCRIPTIONS, make_strategy
from src.strategy.base import Strategy

# Same visible information (our hand, board, tile counts), different hidden hands
HAND = (Tile(3, 4), Tile(3, 5), Tile(3, 0), Tile(6, 6))
BOARD = (Tile(3, 3),)
BONEYARD = (Tile(2, 2), Tile(1, 2))
HIDDEN_HANDS = [
    (Tile(4, 4), Tile(4, 1), Tile(4, 2)),
    (Tile(5, 5), Tile(5, 1), Tile(0, 0)),
    (Tile(0, 1), Tile(0, 2), Tile(0, 4)),
]


def _state(opponent_hand):
    return GameState(
        players_hands=(HAND, opponent_hand),
        boneyard=BONEYARD,
        board=BOARD,
        current_player=0,
        scores=(0, 0),
        round_num=1,
    )


def _moves(make):
    moves = set()
    for hidden in HIDDEN_HANDS:
        state = _state(hidden)
        moves.add(make().choose_move(state, state.get_legal_moves()).tile)
    return moves


@pytest.mark.parametrize("name", list(STRATEGY_DESCRIPTIONS))
def test_move_does_not_depend_on_hidden_hand(name):
    assert len(_moves(lambda: make_strategy(name, seed=1))) == 1


class _Peeker(Strategy):
    """Cheats on purpose: plays the tile the opponent can match least."""

    name = "peeker"

    def choose_move(self, state, legal_moves):
        opp = state.players_hands[1 - state.current_player]
        plays = [m for m in legal_moves if m.action == "play"]

        def matches(m: Move) -> int:
            faces = (m.tile.pips_a, m.tile.pips_b)
            return sum(1 for t in opp if t.pips_a in faces or t.pips_b in faces)

        return min(plays, key=matches)


def test_scenario_detects_peeking():
    """Guard for the test above: a cheating strategy must fail it."""
    assert len(_moves(_Peeker)) > 1
