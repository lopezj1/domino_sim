"""Move model representing a player action in the game."""

from dataclasses import dataclass
from typing import Literal, Optional

from .tile import Tile


@dataclass(frozen=True)
class Move:
    """
    Immutable player move/action.
    
    A move can be:
    - play: Place a tile on the board, on the ``end`` given ("left" or
      "right"). ``end=None`` lets the engine choose (right end first);
      it is also what's used on an empty board.
    - draw: Draw a tile from the boneyard
    - pass: Cannot play or draw
    """
    action: Literal["play", "draw", "pass"]
    tile: Optional[Tile] = None
    end: Optional[Literal["left", "right"]] = None
    
    def __post_init__(self) -> None:
        """Validate move invariants."""
        if self.action == "play" and self.tile is None:
            raise ValueError("play action requires a tile")
        if self.action in ("draw", "pass") and self.tile is not None:
            raise ValueError(f"{self.action} action does not accept a tile")
        if self.end is not None and self.action != "play":
            raise ValueError(f"{self.action} action does not accept an end")
    
    def __repr__(self) -> str:
        """String representation."""
        if self.tile:
            on = f" on {self.end}" if self.end else ""
            return f"Move({self.action}({self.tile}){on})"
        return f"Move({self.action})"
