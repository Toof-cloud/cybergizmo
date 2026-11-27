"""OJT Scenario & Multiple-Choice Quizzes."""

import json
import time

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS


def render_quiz(db: CyberDatabase):
    st.subheader("🎯 OJT Scenario Quizzes")

    track_filter = st.selectbox("Filter by Track", ["All"] + TRACKS, key="quiz_track")
    quizzes = db.get_cards(track=track_filter, card_type="quiz")

    if not quizzes:
        st.info("No quiz questions found for this track yet. Add some in **Manage Decks**!")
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

    st.caption(f"Question {idx + 1} of {len(quizzes)} · **{q['track']}**")

    with st.container(border=True):
        st.markdown(f"#### {q['prompt']}")
        choice = st.radio("Select your answer:", options, key=f"quiz_opt_{q['id']}", index=None)

        if st.button("Submit Answer", use_container_width=True, type="primary", disabled=(choice is None)):
            elapsed_min = max(0.05, min((time.time() - st.session_state["quiz_start_ts"]) / 60.0, 15.0))
            db.log_activity(minutes=elapsed_min, cards=1, quizzes=1)
            st.session_state["quiz_start_ts"] = time.time()
            st.session_state["quiz_submitted"] = True

        if st.session_state.get("quiz_submitted", False):
            if choice == q["answer"]:
                st.success(f"✅ Correct! **{q['answer']}**")
            else:
                st.error(f"❌ Incorrect. Correct answer: **{q['answer']}**")
            if q.get("explanation"):
                st.info(q["explanation"])

            if st.button("Next Question →", use_container_width=True):
                st.session_state["quiz_submitted"] = False
                st.session_state["quiz_idx"] = (idx + 1) % len(quizzes)
                st.rerun()
