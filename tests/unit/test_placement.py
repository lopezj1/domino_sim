"""Choosing which end of the line to play on."""

import pytest

from src.engine.placement import ends_after, place_tile, playable_ends
from src.engine.rules import validate_play_move
from src.models.game_state import GameState
from src.models.move import Move
from src.models.tile import Tile

BOARD = (Tile(2, 3), Tile(3, 5))  # open ends: 2 on the left, 5 on the right


def _state(hand, board=BOARD):
    return GameState(
        players_hands=(tuple(hand), (Tile(0, 0),)),
        boneyard=(),
        board=tuple(board),
        current_player=0,
        scores=(0, 0),
        round_num=1,
    )


class TestPlayableEnds:
    def test_fits_both_ends(self):
        assert playable_ends(BOARD, Tile(2, 5)) == ("right", "left")

    def test_fits_one_end(self):
        assert playable_ends(BOARD, Tile(5, 6)) == ("right",)
        assert playable_ends(BOARD, Tile(1, 2)) == ("left",)

    def test_does_not_fit(self):
        assert playable_ends(BOARD, Tile(0, 1)) == ()

    def test_same_number_on_both_ends_is_one_choice(self):
        board = (Tile(4, 3), Tile(3, 4))  # ends 4 and 4
        assert playable_ends(board, Tile(4, 6)) == ("right",)

    def test_empty_board(self):
        assert playable_ends((), Tile(1, 6)) == (None,)


class TestPlaceTile:
    def test_right_end_orients_tile(self):
        assert place_tile(BOARD, Tile(6, 5), "right")[-1] == Tile(5, 6)
        assert place_tile(BOARD, Tile(6, 5), "right")[-1].pips_a == 5

    def test_left_end_orients_tile(self):
        new = place_tile(BOARD, Tile(2, 1), "left")
        assert (new[0].pips_a, new[0].pips_b) == (1, 2)

    def test_choice_changes_the_open_ends(self):
        assert ends_after(BOARD, Tile(2, 5), "right") == (2, 2)
        assert ends_after(BOARD, Tile(2, 5), "left") == (5, 5)

    def test_default_prefers_right(self):
        assert ends_after(BOARD, Tile(2, 5)) == (2, 2)

    def test_wrong_end_raises(self):
        with pytest.raises(ValueError):
            place_tile(BOARD, Tile(5, 6), "left")


class TestLegalMoves:
    def test_tile_fitting_both_ends_offers_both(self):
        moves = _state([Tile(2, 5), Tile(5, 6)]).get_legal_moves()
        assert {(m.tile, m.end) for m in moves} == {
            (Tile(2, 5), "right"),
            (Tile(2, 5), "left"),
            (Tile(5, 6), "right"),
        }

    def test_validate_rejects_wrong_end(self):
        state = _state([Tile(5, 6)])
        assert validate_play_move(Move("play", Tile(5, 6), "right"), state)
        assert not validate_play_move(Move("play", Tile(5, 6), "left"), state)

    def test_end_only_for_play(self):
        with pytest.raises(ValueError, match="does not accept an end"):
            Move("draw", end="left")
