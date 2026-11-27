"""Gizmo-style Study Session: Spaced-Repetition Flashcards & Cloze Active Recall."""

import re
import time
from datetime import date

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS
from src.srs import calculate_sm2, is_due


def _format_cloze_prompt(prompt: str) -> str:
    """Replace {{answer}} with a clean blank for display."""
    return re.sub(r"\{\{.*?\}\}", " `[ _____ ]` ", prompt)


def _record_study_time(db: CyberDatabase):
    """Automatically log elapsed seconds since the current card was shown."""
    start_ts = st.session_state.get("study_card_start_ts")
    if start_ts:
        elapsed_min = max(0.05, min((time.time() - start_ts) / 60.0, 15.0))
        db.log_activity(minutes=elapsed_min, cards=1)
    st.session_state["study_card_start_ts"] = time.time()


def render_study(db: CyberDatabase):
    st.subheader("🧠 Study Session (Flashcards & Cloze)")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        track_filter = st.selectbox("Track", ["All"] + TRACKS, key="study_track")
    with col_f2:
        mode_filter = st.selectbox("Session Mode", ["Due Today (SRS)", "Cram All Cards"], key="study_mode")

    all_cards = db.get_cards(track=track_filter)
    study_cards = [c for c in all_cards if c["card_type"] in ("flashcard", "cloze")]

    today_str = date.today().isoformat()
    if mode_filter == "Due Today (SRS)":
        queue = [c for c in study_cards if is_due(c, today_str)]
    else:
        queue = study_cards

    if not queue:
        st.success("🎉 You're all caught up for today! Switch to **Cram All Cards** or try **Quizzes / Command Drills**.")
        return

    idx = st.session_state.get("study_idx", 0)
    if idx >= len(queue):
        idx = 0
        st.session_state["study_idx"] = 0

    card = queue[idx]
    if "study_card_start_ts" not in st.session_state:
        st.session_state["study_card_start_ts"] = time.time()

    st.caption(f"Card {idx + 1} of {len(queue)} · **{card['track']}** · `{card['card_type'].upper()}`")

    # Card Container
    with st.container(border=True):
        if card["card_type"] == "cloze":
            st.markdown(f"#### {_format_cloze_prompt(card['prompt'])}")
            user_ans = st.text_input("Type the missing term:", key=f"cloze_in_{card['id']}")
            if st.button("Check Answer", use_container_width=True, type="primary"):
                st.session_state["study_revealed"] = True
                if user_ans.strip().lower() == card["answer"].strip().lower():
                    st.success(f"✅ Exact match! **{card['answer']}**")
                else:
                    st.warning(f"Expected: **{card['answer']}** (you typed: `{user_ans or 'nothing'}`)")
        else:
            st.markdown(f"#### {card['prompt']}")
            if not st.session_state.get("study_revealed", False):
                if st.button("Show Answer", use_container_width=True, type="primary"):
                    st.session_state["study_revealed"] = True
                    st.rerun()

        if st.session_state.get("study_revealed", False):
            st.divider()
            st.markdown(f"**Answer:** {card['answer']}")
            if card.get("explanation"):
                st.info(card["explanation"])

            st.write("How well did you recall this?")
            b1, b2, b3, b4 = st.columns(4)
            ratings = [("Again", b1), ("Hard", b2), ("Good", b3), ("Easy", b4)]
            for label, col in ratings:
                with col:
                    if st.button(label, use_container_width=True, key=f"rate_{label}_{card['id']}"):
                        if mode_filter == "Due Today (SRS)":
                            srs_update = calculate_sm2(card, label)
                            db.update_card_srs(card["id"], srs_update)
                        _record_study_time(db)
                        st.session_state["study_revealed"] = False
                        st.session_state["study_idx"] = (idx + 1) % max(1, len(queue))
                        st.rerun()
