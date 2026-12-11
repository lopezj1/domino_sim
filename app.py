"""Domino simulation UI.

Run with:  streamlit run app.py
Also runs in the browser via stlite (see scripts/build_web.py).
"""

import sys
import time

import altair as alt
import pandas as pd
import streamlit as st

from src.aggregation.monte_carlo import MonteCarloRunner
from src.simulation.runner import GameRunner
from src.strategy import STRATEGY_DESCRIPTIONS, make_strategy

st.set_page_config(page_title="Domino Simulation", page_icon="🁫", layout="wide")

# In the browser (stlite/Pyodide) Python runs a few times slower, so start smaller.
IN_BROWSER = sys.platform == "emscripten"


# --- Cached simulation calls -------------------------------------------------


@st.cache_data
def run_game(strategy_a: str, strategy_b: str, seed: int):
    runner = GameRunner(make_strategy(strategy_a, seed), make_strategy(strategy_b, seed + 1), seed)
    return runner.run()


@st.cache_data
def run_monte_carlo(strategy_a: str, strategy_b: str, num_runs: int, seed: int):
    mc = MonteCarloRunner(
        make_strategy(strategy_a, seed), make_strategy(strategy_b, seed + 1), num_runs, seed
    )
    start = time.monotonic()
    result = mc.run()
    return result, time.monotonic() - start


@st.cache_data
def run_convergence(strategy_a: str, strategy_b: str, num_games: int, num_paths: int, seed: int):
    mc = MonteCarloRunner(
        make_strategy(strategy_a, seed), make_strategy(strategy_b, seed + 1), num_games, seed
    )
    return mc.generate_visualization_data(num_games=num_games, num_paths=num_paths)


# --- Sidebar: matchup --------------------------------------------------------

names = list(STRATEGY_DESCRIPTIONS)
with st.sidebar:
    st.header("Matchup")
    strategy_a = st.selectbox("Strategy A", names, index=names.index("greedy"))
    strategy_b = st.selectbox("Strategy B", names, index=names.index("random"))
    seed = st.number_input("Seed", min_value=0, value=42, step=1)
    st.divider()
    for name, description in STRATEGY_DESCRIPTIONS.items():
        st.caption(f"**{name}**: {description}")

st.title("Domino Simulation")
st.caption(
    "Two-player draw dominoes, first to 100 points. Each round the lower hand wins "
    "the opponent's remaining pips."
)

single_tab, mc_tab, conv_tab = st.tabs(["Single game", "Monte Carlo", "Convergence"])

# --- Single game -------------------------------------------------------------

with single_tab:
    # Results are kept in session state so they survive clicks in other tabs.
    if st.button("Play game", type="primary"):
        st.session_state.game = (strategy_a, strategy_b, int(seed))
    if "game" in st.session_state:
        outcome = run_game(*st.session_state.game)
        rounds = [e.data for e in outcome.trace if e.type == "round_end"]
        final_scores = outcome.trace[-1].data["final_scores"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Winner", outcome.winner, help=f"Seat {outcome.winner_seat}")
        c2.metric("Final score", f"{final_scores[0]} – {final_scores[1]}")
        c3.metric("Rounds", len(rounds))
        c4.metric("Tiles played", outcome.turns)

        scores = pd.DataFrame(
            [r["scores"] for r in rounds],
            columns=[f"A: {st.session_state.game[0]}", f"B: {st.session_state.game[1]}"],
            index=pd.Index([r["round"] for r in rounds], name="Round"),
        )
        st.subheader("Score by round")
        st.line_chart(scores)

        st.subheader("Event trace")
        trace = pd.DataFrame(
            {
                "#": e.timestamp,
                "event": e.type,
                "player": e.data.get("player", e.data.get("winner")),
                "tile": (e.data.get("move") or {}).get("tile"),
                "end": (e.data.get("move") or {}).get("end"),
                "details": str(
                    {k: v for k, v in e.data.items() if k not in ("player", "move")} or ""
                ),
            }
            for e in outcome.trace
        )
        st.dataframe(trace, hide_index=True, width="stretch", height=400)

# --- Monte Carlo -------------------------------------------------------------

with mc_tab:
    num_runs = st.slider("Games", min_value=10, max_value=2000, value=200, step=10)
    if IN_BROWSER:
        st.caption("Running in your browser: about 1 second per 100 games.")
    if st.button("Run comparison", type="primary"):
        st.session_state.mc = (strategy_a, strategy_b, num_runs, int(seed))
    if "mc" in st.session_state:
        result, elapsed = run_monte_carlo(*st.session_state.mc)

        c1, c2, c3 = st.columns(3)
        c1.metric(f"{result.strategy_a} win rate", f"{result.win_rate_a:.1%}")
        c1.caption(f"{result.runs_a_wins} of {result.total_runs} games")
        c2.metric(f"{result.strategy_b} win rate", f"{result.win_rate_b:.1%}")
        c2.caption(f"{result.runs_b_wins} of {result.total_runs} games")
        c3.metric(f"Mean score margin for {result.strategy_a}", f"{result.mean_score_diff_a:+.1f}")
        c3.caption(
            f"95% CI [{result.ci_lower:+.1f}, {result.ci_upper:+.1f}], "
            f"σ = {result.std_dev_score_diff_a:.1f}"
        )
        st.caption(f"Seats alternate every game. Ran in {elapsed:.2f}s.")

        margins = pd.DataFrame(
            {"margin": [
                o.score_differential if o.winner_seat == i % 2 else -o.score_differential
                for i, o in enumerate(result.per_run_outcomes)
            ]}
        )
        st.subheader(f"Final score margin for {result.strategy_a}, per game")
        st.altair_chart(
            alt.Chart(margins)
            .mark_bar()
            .encode(
                alt.X("margin:Q", bin=alt.Bin(maxbins=40), title="Score margin"),
                alt.Y("count():Q", title="Games"),
            ),
            width="stretch",
        )

# --- Convergence -------------------------------------------------------------

with conv_tab:
    st.write(
        f"Independent runs of games, tracking {strategy_a}'s cumulative win rate. "
        "The spread narrows as more games are played."
    )
    c1, c2 = st.columns(2)
    num_games = c1.slider(
        "Games per path", min_value=50, max_value=1000, value=100 if IN_BROWSER else 200, step=50
    )
    num_paths = c2.slider(
        "Paths", min_value=10, max_value=100, value=10 if IN_BROWSER else 20, step=10
    )
    total = num_games * num_paths
    if IN_BROWSER:
        st.caption(f"{total:,} games total, roughly {max(1, round(total / 120))} s in your browser.")
    else:
        st.caption(f"{total:,} games total.")

    if st.button("Run convergence", type="primary"):
        st.session_state.conv = (strategy_a, strategy_b, num_games, num_paths, int(seed))
    if "conv" in st.session_state:
        with st.spinner("Simulating…"):
            data = run_convergence(*st.session_state.conv)
        conv_a = data["strategy_a"]

        long = pd.DataFrame(
            [
                {"game": g, "path": p, "win_rate": rate}
                for p, path in enumerate(data["paths"])
                for g, rate in zip(data["game_numbers"], path)
            ]
        )
        lines = (
            alt.Chart(long)
            .mark_line(strokeWidth=1, opacity=0.35)
            .encode(
                alt.X("game:Q", title="Game number"),
                alt.Y("win_rate:Q", title=f"Cumulative win rate ({conv_a})",
                      scale=alt.Scale(domain=[0, 1])),
                alt.Detail("path:N"),
            )
        )
        final = (
            alt.Chart(pd.DataFrame({"y": [data["final_win_rate_a"]]}))
            .mark_rule(color="firebrick", strokeDash=[6, 4], strokeWidth=2)
            .encode(y="y:Q")
        )
        st.altair_chart(lines + final, width="stretch")
        st.metric(f"Mean final win rate ({conv_a})", f"{data['final_win_rate_a']:.1%}")
        st.caption(f"95% CI [{data['ci_lower']:.1%}, {data['ci_upper']:.1%}] across paths")
