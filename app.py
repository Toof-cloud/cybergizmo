"""CyberGizmo — Main Streamlit Entry Point."""

import time

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import SEED_CARDS, SEED_ROADMAP
from src.ui.dashboard import render_dashboard
from src.ui.drills import render_drills
from src.ui.manage import render_manage
from src.ui.quiz import render_quiz
from src.ui.study import render_study

st.set_page_config(
    page_title="CyberGizmo · OJT Prep",
    page_icon="🛡️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Simple, clean, mobile- and desktop-responsive CSS
st.markdown(
    """
    <style>
    .block-container {
        max-width: 820px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }
    /* GitHub-style activity calendar */
    .gh-wrapper {
        overflow-x: auto;
        padding: 12px;
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    .gh-grid {
        display: flex;
        gap: 4px;
        min-width: max-content;
    }
    .gh-col {
        display: flex;
        flex-direction: column;
        gap: 4px;
    }
    .gh-cell {
        width: 14px;
        height: 14px;
        border-radius: 3px;
    }
    .gh-empty { background: transparent; }
    .gh-0 { background: #1f2937; }
    .gh-1 { background: #14532d; }
    .gh-2 { background: #15803d; }
    .gh-3 { background: #22c55e; }
    .gh-4 { background: #4ade80; }
    .gh-legend {
        display: flex;
        align-items: center;
        gap: 4px;
        justify-content: flex-end;
        margin-top: 8px;
        font-size: 12px;
        color: #9ca3af;
    }
    /* Mobile-friendly touch targets */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.85rem;
            padding-right: 0.85rem;
        }
        .stButton > button {
            min-height: 46px;
            font-size: 1rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_db() -> CyberDatabase:
    db = CyberDatabase()
    db.ensure_seeded(SEED_CARDS, SEED_ROADMAP)
    return db


db = get_db()

# Sidebar: Navigation & Focus Timer
with st.sidebar:
    st.title("🛡️ CyberGizmo")
    st.caption(f"Sync: **{db.mode}**")

    page = st.radio(
        "Navigate",
        ["📊 Dashboard", "🧠 Study", "🎯 Quiz", "💻 Drills", "🗂️ Manage"],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("**⏱️ Focus Timer**")
    if not st.session_state.get("timer_running", False):
        if st.button("▶️ Start Timer", use_container_width=True):
            st.session_state["timer_running"] = True
            st.session_state["timer_start"] = time.time()
            st.rerun()
    else:
        elapsed = (time.time() - st.session_state.get("timer_start", time.time())) / 60.0
        st.info(f"Running: {elapsed:.1f} min")
        if st.button("⏹️ Stop & Log Time", use_container_width=True, type="primary"):
            db.log_activity(minutes=max(0.1, elapsed))
            st.session_state["timer_running"] = False
            st.success(f"Logged {elapsed:.1f} min!")
            st.rerun()

# Route to selected page
if page == "📊 Dashboard":
    render_dashboard(db)
elif page == "🧠 Study":
    render_study(db)
elif page == "🎯 Quiz":
    render_quiz(db)
elif page == "💻 Drills":
    render_drills(db)
elif page == "🗂️ Manage":
    render_manage(db)
