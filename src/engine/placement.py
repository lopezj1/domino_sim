"""Where a tile goes on the line of play. Shared by the engine and strategies."""

from typing import Literal, Optional, Tuple

from src.models.tile import Tile

End = Literal["left", "right"]


def fits(tile: Tile, end_value: int) -> bool:
    """Whether either face of ``tile`` matches ``end_value``."""
    return end_value in (tile.pips_a, tile.pips_b)


def playable_ends(board: Tuple[Tile, ...], tile: Tile) -> Tuple[Optional[End], ...]:
    """
    The distinct ways ``tile`` can be played.

    Returns ``(None,)`` for an empty board, ``()`` if the tile doesn't fit, and
    otherwise the ends it fits. Both ends are offered only when they give
    different results: when the open ends show the same number, placing on
    either side leaves the same position, so only ``"right"`` is offered.
    """
    if not board:
        return (None,)
    left, right = board[0].pips_a, board[-1].pips_b
    ends: Tuple[Optional[End], ...] = ()
    if fits(tile, right):
        ends += ("right",)
    if fits(tile, left) and not (left == right and ends):
        ends += ("left",)
    return ends


def place_tile(
    board: Tuple[Tile, ...], tile: Tile, end: Optional[End] = None
) -> Tuple[Tile, ...]:
    """
    Return the board after playing ``tile`` on ``end``, oriented to match.

    With ``end=None`` the right end is preferred when the tile fits both.
    Raises ``ValueError`` if the tile doesn't fit the requested end.
    """
    if not board:
        return (tile,)
    left, right = board[0].pips_a, board[-1].pips_b
    if end is None:
        end = "right" if fits(tile, right) else "left"
    if end == "right" and fits(tile, right):
        return board + (tile if tile.pips_a == right else tile.flip(),)
    if end == "left" and fits(tile, left):
        return (tile if tile.pips_b == left else tile.flip(),) + board
    raise ValueError(f"Tile {tile} doesn't fit the {end} end ({left}|...|{right})")


def ends_after(
    board: Tuple[Tile, ...], tile: Tile, end: Optional[End] = None
) -> Tuple[int, int]:
    """Open ends (left, right) after playing ``tile`` on ``end``."""
    new_board = place_tile(board, tile, end)
    return new_board[0].pips_a, new_board[-1].pips_b
