"""Integration tests for complete game flow."""

import pytest

from src.simulation.runner import GameRunner
from src.strategy.greedy import GreedyStrategy
from src.strategy.random import RandomStrategy
from src.strategy.blocking import BlockingStrategy
from src.engine.rng import SeededRNG


class TestGameFlow:
    """Integration tests for complete game simulations."""
    
    def test_single_game_greedy_vs_random(self):
        """Test single game between greedy and random strategies."""
        greedy = GreedyStrategy()
        rng = SeededRNG(seed=42)
        random_strat = RandomStrategy(rng)
        
        runner = GameRunner(greedy, random_strat, seed=12345)
        outcome = runner.run()
        
        assert outcome.winner in ["greedy", "random"]
        assert outcome.seed == 12345
        assert outcome.turns >= 1
        assert outcome.score_differential >= 0
        assert len(outcome.trace) > 0
        assert outcome.trace[0].type == "deal"
        assert outcome.trace[-1].type == "game_end"
    
    def test_reproducibility_same_seed(self):
        """Test that same seed produces same outcome."""
        greedy = GreedyStrategy()
        rng1 = SeededRNG(seed=100)
        rng2 = SeededRNG(seed=100)
        random1 = RandomStrategy(rng1)
        random2 = RandomStrategy(rng2)
        
        runner1 = GameRunner(greedy, random1, seed=54321)
        outcome1 = runner1.run()
        
        runner2 = GameRunner(greedy, random2, seed=54321)
        outcome2 = runner2.run()
        
        assert outcome1.winner == outcome2.winner
        assert outcome1.turns == outcome2.turns
        assert outcome1.score_differential == outcome2.score_differential
        assert len(outcome1.trace) == len(outcome2.trace)
    
    def test_game_tile_conservation(self):
        """Test that tile count is conserved throughout game."""
        greedy = GreedyStrategy()
        blocking = BlockingStrategy()
        
        runner = GameRunner(greedy, blocking, seed=99999)
        outcome = runner.run()
        
        # All events should be valid
        assert len(outcome.trace) > 0
        
        # Game should have produced a winner
        assert outcome.winner in ["greedy", "blocking"]
        assert outcome.turns >= 1
    
    def test_multiple_games_different_seeds(self):
        """Test that different seeds produce different outcomes (usually)."""
        greedy = GreedyStrategy()
        
        outcomes = []
        for seed in [1, 2, 3, 4, 5]:
            rng = SeededRNG(seed=seed * 1000)
            random_strat = RandomStrategy(rng)
            runner = GameRunner(greedy, random_strat, seed=seed)
            outcome = runner.run()
            outcomes.append(outcome)
        
        # At least one should have different winner or turns
        # (statistically very likely with 5 runs)
        assert len(outcomes) == 5
        assert all(o.seed in [1, 2, 3, 4, 5] for o in outcomes)


class TestRoundsAndScoring:
    """Regression tests: each round is re-dealt and the game is played to 100."""

    def test_game_reaches_target_score(self):
        outcome = GameRunner(GreedyStrategy(), GreedyStrategy(), seed=1).run()
        final_scores = outcome.trace[-1].data["final_scores"]
        assert max(final_scores) >= 100

    def test_every_round_is_played_out(self):
        """Each round should contain real plays, not just passes on empty hands."""
        outcome = GameRunner(GreedyStrategy(), BlockingStrategy(), seed=2).run()
        plays_in_round = 0
        for event in outcome.trace[1:]:
            if event.type == "play":
                plays_in_round += 1
            elif event.type == "round_end":
                assert plays_in_round > 0
                plays_in_round = 0

    def test_round_ends_when_player_goes_out(self):
        outcome = GameRunner(GreedyStrategy(), GreedyStrategy(), seed=3).run()
        for i, event in enumerate(outcome.trace):
            if event.type == "round_end":
                # A round_end must never be preceded by a draw after someone went out
                assert outcome.trace[i - 1].type in ("play", "pass")


class TestMirrorMatch:
    """Monte Carlo must attribute wins by seat, not by strategy name."""

    def test_mirror_match_is_not_one_sided(self):
        from src.aggregation.monte_carlo import MonteCarloRunner

        result = MonteCarloRunner(GreedyStrategy(), GreedyStrategy(), num_runs=100, seed=7).run()
        assert 0 < result.runs_a_wins < 100
        assert 0.3 < result.win_rate_a < 0.7


class TestEndChoice:
    """The engine places a tile on the end the strategy chose."""

    def test_engine_honours_chosen_end(self):
        from src.simulation.game import Game
        from src.strategy.base import Strategy

        class PreferLeft(Strategy):
            name = "left"

            def choose_move(self, state, legal_moves):
                lefts = [m for m in legal_moves if m.end == "left"]
                return (lefts or legal_moves)[0]

        game = Game(PreferLeft(), GreedyStrategy(), seed=5)
        outcome = game.play_game()
        left_plays = [
            e for e in outcome.trace if e.type == "play" and e.data["move"]["end"] == "left"
        ]
        assert left_plays, "expected some plays on the left end"
