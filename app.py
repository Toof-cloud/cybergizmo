"""CyberGizmo — Main Streamlit Entry Point (Apple / macOS-inspired UI)."""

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

# Apple / macOS-inspired dark UI CSS (responsive across PC, laptop, and phone)
st.markdown(
    """
    <style>
    :root {
        --apple-bg: #000000;
        --apple-surface: rgba(28, 28, 30, 0.82);
        --apple-surface-elevated: rgba(44, 44, 46, 0.72);
        --apple-border: rgba(255, 255, 255, 0.09);
        --apple-text: #F5F5F7;
        --apple-muted: #98989D;
        --apple-blue: #0A84FF;
        --apple-green: #30D158;
        --apple-amber: #FF9F0A;
        --apple-red: #FF453A;
    }

    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Segoe UI", sans-serif !important;
        -webkit-font-smoothing: antialiased;
        color: var(--apple-text);
    }

    .stApp {
        background: radial-gradient(circle at 50% -15%, rgba(10, 132, 255, 0.14), transparent 48%), #000000;
    }

    .block-container {
        max-width: 840px;
        padding-top: 1.25rem;
        padding-bottom: 3.5rem;
    }

    /* Hide default Streamlit chrome clutter */
    #MainMenu, footer { visibility: hidden; }
    header[data-testid="stHeader"] {
        background: rgba(0, 0, 0, 0.65);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
    }

    /* Top App Header */
    .apple-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 1rem;
        padding: 4px 2px;
    }
    .apple-brand {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .apple-brand-icon {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: linear-gradient(135deg, #0A84FF 0%, #30D158 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        box-shadow: 0 4px 16px rgba(10, 132, 255, 0.28);
    }
    .apple-brand-title {
        font-size: 1.2rem;
        font-weight: 600;
        letter-spacing: -0.02em;
        line-height: 1.1;
        color: #F5F5F7;
    }
    .apple-brand-sub {
        font-size: 0.78rem;
        color: var(--apple-muted);
    }
    .apple-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 11px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid var(--apple-border);
        font-size: 0.76rem;
        font-weight: 500;
        color: #D1D1D6;
    }
    .apple-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--apple-green);
        box-shadow: 0 0 8px rgba(48, 209, 88, 0.7);
    }

    /* Glassmorphic Apple Card */
    .apple-card {
        background: var(--apple-surface);
        backdrop-filter: blur(22px);
        -webkit-backdrop-filter: blur(22px);
        border: 1px solid var(--apple-border);
        border-radius: 18px;
        padding: 22px 24px;
        margin-bottom: 1rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    }
    .apple-stage-card {
        background: linear-gradient(180deg, rgba(36, 36, 39, 0.88) 0%, rgba(24, 24, 27, 0.92) 100%);
        border: 1px solid rgba(255, 255, 255, 0.11);
        border-radius: 22px;
        padding: 28px 26px;
        margin: 0.75rem 0 1rem 0;
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.45);
    }
    .apple-meta-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 14px;
    }
    .apple-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.01em;
        background: rgba(10, 132, 255, 0.16);
        color: #64D2FF;
        border: 1px solid rgba(10, 132, 255, 0.25);
    }
    .apple-prompt {
        font-size: 1.24rem;
        font-weight: 600;
        letter-spacing: -0.015em;
        line-height: 1.45;
        color: #F5F5F7;
        margin: 0;
    }
    .apple-answer-box {
        margin-top: 16px;
        padding: 16px 18px;
        border-radius: 14px;
        background: rgba(48, 209, 88, 0.09);
        border: 1px solid rgba(48, 209, 88, 0.25);
    }
    .apple-answer-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--apple-green);
        font-weight: 700;
        margin-bottom: 4px;
    }
    .apple-answer-text {
        font-size: 1.02rem;
        line-height: 1.5;
        color: #F5F5F7;
    }

    /* Responsive 4-col -> 2-col KPI Grid */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 1.25rem;
    }
    .kpi-card {
        background: var(--apple-surface);
        border: 1px solid var(--apple-border);
        border-radius: 16px;
        padding: 15px 16px;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 500;
        color: var(--apple-muted);
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: #F5F5F7;
        line-height: 1.15;
    }
    .kpi-sub {
        font-size: 0.74rem;
        color: var(--apple-muted);
        margin-top: 4px;
    }

    /* Section Headings */
    .section-title {
        font-size: 1.02rem;
        font-weight: 600;
        letter-spacing: -0.015em;
        color: #F5F5F7;
        margin: 1.15rem 0 0.65rem 0;
    }

    /* Track Progress Row */
    .track-row {
        background: var(--apple-surface);
        border: 1px solid var(--apple-border);
        border-radius: 14px;
        padding: 13px 16px;
        margin-bottom: 10px;
    }
    .track-row-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.9rem;
        font-weight: 500;
        margin-bottom: 8px;
    }
    .track-row-meta {
        font-size: 0.78rem;
        color: var(--apple-muted);
    }
    .track-bar-bg {
        height: 7px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        overflow: hidden;
    }
    .track-bar-fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #0A84FF, #30D158);
        transition: width 0.35s ease;
    }

    /* GitHub-style Activity Calendar (Apple Green Ramp) */
    .gh-wrapper {
        overflow-x: auto;
        padding: 16px 18px;
        background: var(--apple-surface);
        border: 1px solid var(--apple-border);
        border-radius: 18px;
        margin-bottom: 1rem;
    }
    .gh-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
        font-size: 0.82rem;
        color: var(--apple-muted);
    }
    .gh-grid {
        display: flex;
        gap: 5px;
        min-width: max-content;
    }
    .gh-col {
        display: flex;
        flex-direction: column;
        gap: 5px;
    }
    .gh-cell {
        width: 14px;
        height: 14px;
        border-radius: 4px;
    }
    .gh-empty { background: transparent; }
    .gh-0 { background: rgba(255, 255, 255, 0.06); }
    .gh-1 { background: #0e4429; }
    .gh-2 { background: #006d32; }
    .gh-3 { background: #26a641; }
    .gh-4 { background: #30D158; box-shadow: 0 0 6px rgba(48, 209, 88, 0.45); }
    .gh-legend {
        display: flex;
        align-items: center;
        gap: 5px;
        justify-content: flex-end;
        margin-top: 10px;
        font-size: 0.74rem;
        color: var(--apple-muted);
    }

    /* Apple-style Buttons & Inputs */
    .stButton > button {
        border-radius: 12px !important;
        border: 1px solid var(--apple-border) !important;
        background: rgba(255, 255, 255, 0.07) !important;
        color: #F5F5F7 !important;
        font-weight: 500 !important;
        transition: all 0.16s ease !important;
        min-height: 42px;
    }
    .stButton > button:hover {
        background: rgba(255, 255, 255, 0.13) !important;
        border-color: rgba(255, 255, 255, 0.18) !important;
        transform: translateY(-1px);
    }
    .stButton > button[kind="primary"] {
        background: #0A84FF !important;
        border-color: transparent !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #2492FF !important;
    }

    /* Segmented Navigation Styling */
    div[data-testid="stSegmentedControl"] {
        background: rgba(28, 28, 30, 0.85);
        border: 1px solid var(--apple-border);
        border-radius: 14px;
        padding: 4px;
        margin-bottom: 1.1rem;
    }

    /* Streamlit native containers & expanders */
    div[data-testid="stExpander"] {
        background: var(--apple-surface);
        border: 1px solid var(--apple-border) !important;
        border-radius: 14px !important;
        overflow: hidden;
    }
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div {
        background-color: rgba(28, 28, 30, 0.9) !important;
        border-color: var(--apple-border) !important;
        border-radius: 12px !important;
    }

    /* Mobile-first adjustments */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.9rem;
            padding-right: 0.9rem;
            padding-top: 0.75rem;
        }
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
        }
        .kpi-value {
            font-size: 1.25rem;
        }
        .apple-stage-card {
            padding: 20px 18px;
            border-radius: 18px;
        }
        .apple-prompt {
            font-size: 1.08rem;
        }
        .stButton > button {
            min-height: 46px;
            font-size: 0.96rem !important;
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

# Clean Apple-style Top Bar
sync_label = "Cloud Sync" if db.mode == "Supabase Cloud" else "Local Mode"
st.markdown(
    f"""
    <div class="apple-topbar">
        <div class="apple-brand">
            <div class="apple-brand-icon">🛡️</div>
            <div>
                <div class="apple-brand-title">CyberGizmo</div>
                <div class="apple-brand-sub">Cybersecurity OJT Readiness</div>
            </div>
        </div>
        <div class="apple-pill">
            <span class="apple-dot"></span>
            <span>{sync_label}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar: Minimal Focus Timer (stays out of the way on mobile)
with st.sidebar:
    st.markdown("### ⏱️ Focus Timer")
    st.caption("Track deep-study sessions outside of cards.")
    if not st.session_state.get("timer_running", False):
        if st.button("Start Focus Session", use_container_width=True, type="primary"):
            st.session_state["timer_running"] = True
            st.session_state["timer_start"] = time.time()
            st.rerun()
    else:
        elapsed = (time.time() - st.session_state.get("timer_start", time.time())) / 60.0
        st.info(f"Active: **{elapsed:.1f} min**")
        if st.button("Stop & Log Time", use_container_width=True, type="primary"):
            db.log_activity(minutes=max(0.1, elapsed))
            st.session_state["timer_running"] = False
            st.success(f"Logged {elapsed:.1f} min")
            st.rerun()

# Top macOS-style Segmented Navigation (works effortlessly on Phone, Laptop & PC)
NAV_OPTIONS = ["Overview", "Study", "Quizzes", "Drills", "Decks"]
if hasattr(st, "segmented_control"):
    page = st.segmented_control(
        "Navigation",
        NAV_OPTIONS,
        default="Overview",
        selection_mode="single",
        label_visibility="collapsed",
        width="stretch",
    )
    if not page:
        page = "Overview"
else:
    page = st.radio("Navigation", NAV_OPTIONS, horizontal=True, label_visibility="collapsed")

# Route to selected page
if page == "Overview":
    render_dashboard(db)
elif page == "Study":
    render_study(db)
elif page == "Quizzes":
    render_quiz(db)
elif page == "Drills":
    render_drills(db)
elif page == "Decks":
    render_manage(db)
