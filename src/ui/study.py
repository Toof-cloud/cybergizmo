"""Gizmo-style Study Session: Apple-inspired Flashcards & Cloze Active Recall."""

import html
import re
import time
from datetime import date

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS
from src.srs import calculate_sm2, is_due


def _format_cloze_html(prompt: str) -> str:
    escaped = html.escape(prompt)
    return re.sub(
        r"\{\{.*?\}\}",
        '<span style="display:inline-block;padding:1px 10px;border-radius:8px;background:rgba(10,132,255,0.2);color:#64D2FF;font-family:monospace;">_____</span>',
        escaped,
    )


def _record_study_time(db: CyberDatabase):
    start_ts = st.session_state.get("study_card_start_ts")
    if start_ts:
        elapsed_min = max(0.05, min((time.time() - start_ts) / 60.0, 15.0))
        db.log_activity(minutes=elapsed_min, cards=1)
    st.session_state["study_card_start_ts"] = time.time()


def render_study(db: CyberDatabase):
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        track_filter = st.selectbox("Track", ["All"] + TRACKS, key="study_track")
    with col_f2:
        mode_filter = st.selectbox("Mode", ["Due Today (SRS)", "Cram All Cards"], key="study_mode")

    all_cards = db.get_cards(track=track_filter)
    study_cards = [c for c in all_cards if c["card_type"] in ("flashcard", "cloze")]

    today_str = date.today().isoformat()
    queue = [c for c in study_cards if is_due(c, today_str)] if mode_filter == "Due Today (SRS)" else study_cards

    if not queue:
        st.markdown(
            """
            <div class="apple-stage-card" style="text-align:center;">
                <div style="font-size:2rem;margin-bottom:8px;">✨</div>
                <div class="apple-prompt">All caught up for today</div>
                <div style="color:#98989D;margin-top:6px;font-size:0.9rem;">
                    Switch to <strong>Cram All Cards</strong> or jump into <strong>Quizzes</strong> &amp; <strong>Drills</strong>.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    idx = st.session_state.get("study_idx", 0)
    if idx >= len(queue):
        idx = 0
        st.session_state["study_idx"] = 0

    card = queue[idx]
    if "study_card_start_ts" not in st.session_state:
        st.session_state["study_card_start_ts"] = time.time()

    prompt_html = _format_cloze_html(card["prompt"]) if card["card_type"] == "cloze" else html.escape(card["prompt"])
    revealed = st.session_state.get("study_revealed", False)

    answer_html = ""
    if revealed:
        expl = f'<div style="margin-top:8px;font-size:0.88rem;color:#D1D1D6;">{html.escape(card["explanation"])}</div>' if card.get("explanation") else ""
        answer_html = f"""
        <div class="apple-answer-box">
            <div class="apple-answer-label">Answer</div>
            <div class="apple-answer-text">{html.escape(card["answer"])}</div>
            {expl}
        </div>
        """

    st.markdown(
        f"""
        <div class="apple-stage-card">
            <div class="apple-meta-row">
                <span class="apple-badge">{html.escape(card["track"])} · {card["card_type"].upper()}</span>
                <span style="font-size:0.8rem;color:#98989D;">{idx + 1} / {len(queue)}</span>
            </div>
            <div class="apple-prompt">{prompt_html}</div>
            {answer_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if card["card_type"] == "cloze" and not revealed:
        user_ans = st.text_input("Fill in the blank", placeholder="Type your answer...", key=f"cloze_in_{card['id']}", label_visibility="collapsed")
        if st.button("Check Answer", use_container_width=True, type="primary"):
            st.session_state["study_revealed"] = True
            st.session_state["cloze_last_input"] = user_ans
            st.rerun()
    elif not revealed:
        if st.button("Reveal Answer", use_container_width=True, type="primary"):
            st.session_state["study_revealed"] = True
            st.rerun()

    if revealed:
        if card["card_type"] == "cloze" and "cloze_last_input" in st.session_state:
            typed = st.session_state["cloze_last_input"].strip()
            if typed.lower() == card["answer"].strip().lower():
                st.success(f"Exact match: **{card['answer']}**")
            else:
                st.warning(f"You typed `{typed or 'nothing'}` · Expected **{card['answer']}**")

        st.caption("Rate your recall to schedule next review")
        b1, b2, b3, b4 = st.columns(4)
        for label, col in [("Again", b1), ("Hard", b2), ("Good", b3), ("Easy", b4)]:
            with col:
                if st.button(label, use_container_width=True, key=f"rate_{label}_{card['id']}"):
                    if mode_filter == "Due Today (SRS)":
                        srs_update = calculate_sm2(card, label)
                        db.update_card_srs(card["id"], srs_update)
                    _record_study_time(db)
                    st.session_state["study_revealed"] = False
                    st.session_state.pop("cloze_last_input", None)
                    st.session_state["study_idx"] = (idx + 1) % max(1, len(queue))
                    st.rerun()
