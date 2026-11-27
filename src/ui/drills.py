"""Command & Tool Drills (nmap, Wireshark, tcpdump, Linux, PowerShell)."""

import time

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS


def render_drills(db: CyberDatabase):
    st.subheader("💻 Command & Tool Drills")

    track_filter = st.selectbox("Filter by Track", ["All"] + TRACKS, key="drill_track")
    drills = db.get_cards(track=track_filter, card_type="command")

    if not drills:
        st.info("No command drills found for this track yet. Add some in **Manage Decks**!")
        return

    idx = st.session_state.get("drill_idx", 0)
    if idx >= len(drills):
        idx = 0
        st.session_state["drill_idx"] = 0

    d = drills[idx]
    if "drill_start_ts" not in st.session_state:
        st.session_state["drill_start_ts"] = time.time()

    st.caption(f"Drill {idx + 1} of {len(drills)} · **{d['track']}**")

    with st.container(border=True):
        st.markdown(f"#### {d['prompt']}")
        user_cmd = st.text_input("Enter command:", placeholder="e.g., nmap -sS -sV ...", key=f"cmd_in_{d['id']}")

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

        if st.session_state.get("drill_checked", False):
            norm_user = " ".join(user_cmd.strip().split())
            norm_ans = " ".join(d["answer"].strip().split())
            if norm_user == norm_ans:
                st.success(f"✅ Spot on! `{d['answer']}`")
            else:
                st.warning(f"Reference command:\n```bash\n{d['answer']}\n```")
            if d.get("explanation"):
                st.info(d["explanation"])

            if st.button("Next Drill →", use_container_width=True):
                st.session_state["drill_checked"] = False
                st.session_state["drill_idx"] = (idx + 1) % len(drills)
                st.rerun()
