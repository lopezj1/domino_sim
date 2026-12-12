"""Domino simulation UI.

Run with:  streamlit run app.py
Also runs in the browser via stlite (see scripts/build_web.py), which calls
``main()`` with top-level await.
"""

import asyncio
import sys
import time
from typing import Any, Generator, TypeVar

import altair as alt
import pandas as pd
import streamlit as st

from src.aggregation.monte_carlo import MonteCarloRunner
from src.simulation.runner import GameRunner
from src.strategy import STRATEGY_DESCRIPTIONS, make_strategy

# In the browser (stlite/Pyodide) Python runs a few times slower, so start smaller.
IN_BROWSER = sys.platform == "emscripten"

T = TypeVar("T")


async def ui_pause() -> None:
    """
    Let the page redraw. In the browser, Python and the page updates share one
    thread, so nothing appears on screen until Python pauses.
    """
    await asyncio.sleep(0.05)


async def run_with_progress(
    steps: Generator[int, None, T], total: int, label: str
) -> T:
    """Drive a step generator, showing a progress bar while it runs."""
    bar = st.progress(0.0, text=f"{label}: 0 of {total:,} games")
    await ui_pause()
    last_update = time.monotonic()
    while True:
        try:
            done = next(steps)
        except StopIteration as stop:
            bar.empty()
            return stop.value
        if time.monotonic() - last_update > 0.1:
            bar.progress(done / total, text=f"{label}: {done:,} of {total:,} games")
            await ui_pause()
            last_update = time.monotonic()


# Run buttons, by widget key, and the status shown while each one works
BUSY_LABELS = {
    "play_game": "Playing a game",
    "run_mc": "Running the comparison",
    "run_conv": "Running the convergence paths",
}


def runner_for(strategy_a: str, strategy_b: str, num_runs: int, seed: int) -> MonteCarloRunner:
    return MonteCarloRunner(
        make_strategy(strategy_a, seed), make_strategy(strategy_b, seed + 1), num_runs, seed
    )


async def main() -> None:
    st.set_page_config(page_title="Domino Simulation", page_icon="🁫", layout="wide")

    # --- Sidebar: matchup ----------------------------------------------------

    names = list(STRATEGY_DESCRIPTIONS)
    with st.sidebar:
        st.header("Matchup")
        strategy_a = st.selectbox("Strategy A", names, index=names.index("greedy"))
        strategy_b = st.selectbox("Strategy B", names, index=names.index("random"))
        seed = int(st.number_input("Seed", min_value=0, value=42, step=1))
        st.divider()
        for name, description in STRATEGY_DESCRIPTIONS.items():
            st.caption(f"**{name}**: {description}")

    st.title("Domino Simulation")
    st.caption(
        "Two-player draw dominoes, first to 100 points. Each round the lower hand wins "
        "the opponent's remaining pips."
    )

    # Acknowledge a click straight away. Redrawing earlier results can take a
    # moment in the browser before the run itself (and its progress bar) starts.
    status = st.empty()
    busy = [label for key, label in BUSY_LABELS.items() if st.session_state.get(key)]
    if busy:
        status.info(f"{busy[0]}…", icon="⏳")
        await ui_pause()

    single_tab, mc_tab, conv_tab = st.tabs(["Single game", "Monte Carlo", "Convergence"])

    # Results are kept in session state so they survive clicks in other tabs.

    # --- Single game ---------------------------------------------------------

    with single_tab:
        if st.button("Play game", type="primary", key="play_game"):
            runner = GameRunner(
                make_strategy(strategy_a, seed), make_strategy(strategy_b, seed + 1), seed
            )
            st.session_state.game = ((strategy_a, strategy_b), runner.run())
        if "game" in st.session_state:
            show_game(*st.session_state.game)

    # --- Monte Carlo ---------------------------------------------------------

    with mc_tab:
        num_runs = st.slider("Games", min_value=10, max_value=2000, value=200, step=10)
        if IN_BROWSER:
            st.caption("Running in your browser: about 1 second per 100 games.")
        if st.button("Run comparison", type="primary", key="run_mc"):
            start = time.monotonic()
            result = await run_with_progress(
                runner_for(strategy_a, strategy_b, num_runs, seed).run_steps(),
                num_runs,
                "Simulating",
            )
            st.session_state.mc = (result, time.monotonic() - start)
        if "mc" in st.session_state:
            show_monte_carlo(*st.session_state.mc)

    # --- Convergence ---------------------------------------------------------

    with conv_tab:
        st.write(
            f"Independent runs of games, tracking {strategy_a}'s cumulative win rate. "
            "The spread narrows as more games are played."
        )
        c1, c2 = st.columns(2)
        num_games = c1.slider(
            "Games per path", min_value=50, max_value=1000,
            value=100 if IN_BROWSER else 200, step=50,
        )
        num_paths = c2.slider(
            "Paths", min_value=10, max_value=100, value=10 if IN_BROWSER else 20, step=10
        )
        total = num_games * num_paths
        if IN_BROWSER:
            st.caption(
                f"{total:,} games total, roughly {max(1, round(total / 120))} s in your browser."
            )
        else:
            st.caption(f"{total:,} games total.")

        if st.button("Run convergence", type="primary", key="run_conv"):
            st.session_state.conv = await run_with_progress(
                runner_for(strategy_a, strategy_b, num_games, seed).visualization_steps(
                    num_games=num_games, num_paths=num_paths
                ),
                total,
                "Simulating",
            )
        if "conv" in st.session_state:
            show_convergence(st.session_state.conv)

    status.empty()


def show_game(names: tuple, outcome: Any) -> None:
    rounds = [e.data for e in outcome.trace if e.type == "round_end"]
    final_scores = outcome.trace[-1].data["final_scores"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Winner", outcome.winner, help=f"Seat {outcome.winner_seat}")
    c2.metric("Final score", f"{final_scores[0]} – {final_scores[1]}")
    c3.metric("Rounds", len(rounds))
    c4.metric("Tiles played", outcome.turns)

    scores = pd.DataFrame(
        [r["scores"] for r in rounds],
        columns=[f"A: {names[0]}", f"B: {names[1]}"],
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


def show_monte_carlo(result: Any, elapsed: float) -> None:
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


def show_convergence(data: dict) -> None:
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


if __name__ == "__main__":
    # `streamlit run app.py`. In the browser, stlite's entrypoint awaits main() instead.
    asyncio.run(main())
