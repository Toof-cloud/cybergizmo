"""OJT Scenario & Multiple-Choice Quizzes (Apple-inspired UI)."""

import html
import json
import time

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS


def render_quiz(db: CyberDatabase):
    track_filter = st.selectbox("Track", ["All"] + TRACKS, key="quiz_track")
    quizzes = db.get_cards(track=track_filter, card_type="quiz")

    if not quizzes:
        st.info("No quiz questions for this track yet. Add some under **Decks**.")
        return

    idx = st.session_state.get("quiz_idx", 0)
    if idx >= len(quizzes):
        idx = 0
        st.session_state["quiz_idx"] = 0

    q = quizzes[idx]
    if "quiz_start_ts" not in st.session_state:
        st.session_state["quiz_start_ts"] = time.time()

    try:
        options = json.loads(q.get("options_json") or "[]")
    except Exception:
        options = []

    st.markdown(
        f"""
        <div class="apple-stage-card">
            <div class="apple-meta-row">
                <span class="apple-badge">{html.escape(q["track"])} · SCENARIO</span>
                <span style="font-size:0.8rem;color:#98989D;">{idx + 1} / {len(quizzes)}</span>
            </div>
            <div class="apple-prompt">{html.escape(q["prompt"])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    choice = st.radio("Choose the best action or answer:", options, key=f"quiz_opt_{q['id']}", index=None)

    if not st.session_state.get("quiz_submitted", False):
        if st.button("Submit Answer", use_container_width=True, type="primary", disabled=(choice is None)):
            elapsed_min = max(0.05, min((time.time() - st.session_state["quiz_start_ts"]) / 60.0, 15.0))
            db.log_activity(minutes=elapsed_min, cards=1, quizzes=1)
            st.session_state["quiz_start_ts"] = time.time()
            st.session_state["quiz_submitted"] = True
            st.rerun()
    else:
        if choice == q["answer"]:
            st.success(f"Correct — **{q['answer']}**")
        else:
            st.error(f"Incorrect — Correct answer: **{q['answer']}**")
        if q.get("explanation"):
            st.info(q["explanation"])

        if st.button("Next Scenario →", use_container_width=True, type="primary"):
            st.session_state["quiz_submitted"] = False
            st.session_state["quiz_idx"] = (idx + 1) % len(quizzes)
            st.rerun()
