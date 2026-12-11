"""Tests for SmartStrategy."""

from src.aggregation.monte_carlo import MonteCarloRunner
from src.models.game_state import GameState
from src.models.tile import Tile
from src.strategy import make_strategy
from src.strategy.smart import SmartStrategy, resulting_ends


def _state(p0_hand, p1_hand, board=(Tile(3, 3),), boneyard=()):
    return GameState(
        players_hands=(tuple(p0_hand), tuple(p1_hand)),
        boneyard=tuple(boneyard),
        board=tuple(board),
        current_player=0,
        scores=(0, 0),
        round_num=1,
    )


def test_returns_a_legal_move():
    state = _state([Tile(3, 4), Tile(3, 5), Tile(6, 6)], [Tile(1, 1)])
    legal = state.get_legal_moves()
    assert SmartStrategy().choose_move(state, legal) in legal


def test_draws_or_passes_without_plays():
    state = _state([Tile(4, 5)], [Tile(2, 2)], boneyard=[Tile(0, 0)])
    assert SmartStrategy().choose_move(state, state.get_legal_moves()).action == "draw"


def test_never_reads_opponent_hand():
    """Same visible information, different hidden opponent hands: same move."""
    hand = [Tile(3, 4), Tile(3, 5), Tile(3, 0), Tile(6, 6)]
    boneyard = [Tile(2, 2), Tile(1, 2)]
    opponent_a = [Tile(4, 4), Tile(4, 1), Tile(4, 2)]
    opponent_b = [Tile(5, 5), Tile(5, 1), Tile(0, 0)]
    smart_moves, blocking_moves = set(), set()
    for opp in (opponent_a, opponent_b):
        state = _state(hand, opp, boneyard=boneyard)
        legal = state.get_legal_moves()
        smart_moves.add(SmartStrategy().choose_move(state, legal).tile)
        blocking_moves.add(make_strategy("blocking").choose_move(state, legal).tile)
    assert len(smart_moves) == 1
    # Sanity check that this scenario can tell: blocking peeks, so its move changes
    assert len(blocking_moves) == 2


def test_resulting_ends_matches_engine_placement():
    board = (Tile(2, 3), Tile(3, 5))  # ends 2 and 5
    assert resulting_ends(board, Tile(5, 6)) == (2, 6)
    assert resulting_ends(board, Tile(6, 5)) == (2, 6)
    assert resulting_ends(board, Tile(1, 2)) == (1, 5)
    assert resulting_ends((), Tile(4, 1)) == (4, 1)


def test_beats_blocking():
    result = MonteCarloRunner(
        make_strategy("smart"), make_strategy("blocking"), num_runs=300, seed=2024
    ).run()
    assert result.win_rate_a > 0.5
    assert result.ci_lower > 0
