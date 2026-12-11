"""Game rules: move validation and scoring."""

from typing import Tuple

from src.engine.placement import place_tile
from src.models.game_state import GameState
from src.models.move import Move
from src.models.tile import Tile


def validate_play_move(move: Move, state: GameState) -> bool:
    """
    Validate that a play move is legal.
    
    Args:
        move: Move to validate (must be action='play')
        state: Current game state
    
    Returns:
        True if move is legal, False otherwise
    """
    if move.action != "play" or move.tile is None:
        return False
    
    tile = move.tile
    player_hand = state.players_hands[state.current_player]
    
    # Tile must be in player's hand
    if tile not in player_hand:
        return False
    
    # The tile must fit the requested end (either end if none was requested)
    try:
        place_tile(state.board, tile, move.end)
    except ValueError:
        return False
    return True


def calculate_hand_pips(hand: Tuple[Tile, ...]) -> int:
    """Calculate total pips in a hand."""
    return sum(tile.total_pips for tile in hand)


def calculate_round_winner(hand_0: Tuple[Tile, ...], hand_1: Tuple[Tile, ...]) -> int:
    """
    Calculate round winner based on hand pip counts.
    
    Winner is player with lowest pip count.
    
    Args:
        hand_0: Player 0's remaining tiles
        hand_1: Player 1's remaining tiles
    
    Returns:
        0 or 1 (winning player index)
    """
    pips_0 = calculate_hand_pips(hand_0)
    pips_1 = calculate_hand_pips(hand_1)
    
    if pips_0 <= pips_1:
        return 0
    return 1


def calculate_round_score(winner: int, loser_hand: Tuple[Tile, ...]) -> int:
    """
    Calculate points awarded to winner in a round.
    
    Winner receives loser's hand pip count as points.
    
    Args:
        winner: Winner index (0 or 1)
        loser_hand: Loser's remaining tiles
    
    Returns:
        Points awarded to winner
    """
    return calculate_hand_pips(loser_hand)
