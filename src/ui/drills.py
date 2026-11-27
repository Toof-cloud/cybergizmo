"""Command & Tool Drills (Apple-inspired UI)."""

import html
import time

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS


def render_drills(db: CyberDatabase):
    track_filter = st.selectbox("Track", ["All"] + TRACKS, key="drill_track")
    drills = db.get_cards(track=track_filter, card_type="command")

    if not drills:
        st.info("No command drills for this track yet. Add some under **Decks**.")
        return

    idx = st.session_state.get("drill_idx", 0)
    if idx >= len(drills):
        idx = 0
        st.session_state["drill_idx"] = 0

    d = drills[idx]
    if "drill_start_ts" not in st.session_state:
        st.session_state["drill_start_ts"] = time.time()

    st.markdown(
        f"""
        <div class="apple-stage-card">
            <div class="apple-meta-row">
                <span class="apple-badge">{html.escape(d["track"])} · CLI DRILL</span>
                <span style="font-size:0.8rem;color:#98989D;">{idx + 1} / {len(drills)}</span>
            </div>
            <div class="apple-prompt">{html.escape(d["prompt"])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    user_cmd = st.text_input("Command", placeholder="$ nmap -sS -sV ...", key=f"cmd_in_{d['id']}", label_visibility="collapsed")

    if not st.session_state.get("drill_checked", False):
        c1, c2 = st.columns(2)
        with c1:
            check_clicked = st.button("Check Command", use_container_width=True, type="primary")
        with c2:
            reveal_clicked = st.button("Reveal Solution", use_container_width=True)

        if check_clicked or reveal_clicked:
            elapsed_min = max(0.05, min((time.time() - st.session_state["drill_start_ts"]) / 60.0, 15.0))
            db.log_activity(minutes=elapsed_min, cards=1, drills=1)
            st.session_state["drill_start_ts"] = time.time()
            st.session_state["drill_checked"] = True
            st.rerun()
    else:
        norm_user = " ".join(user_cmd.strip().split())
        norm_ans = " ".join(d["answer"].strip().split())
        if norm_user == norm_ans:
            st.success(f"Exact match: `{d['answer']}`")
        else:
            st.warning("Reference command:")
            st.code(d["answer"], language="bash")
        if d.get("explanation"):
            st.info(d["explanation"])

        if st.button("Next Drill →", use_container_width=True, type="primary"):
            st.session_state["drill_checked"] = False
            st.session_state["drill_idx"] = (idx + 1) % len(drills)
            st.rerun()
