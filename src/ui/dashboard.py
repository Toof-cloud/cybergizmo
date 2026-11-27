"""Dashboard: Apple-inspired OJT readiness, time tracker, GitHub-style calendar, and 8-week roadmap."""

import html
from datetime import date, timedelta
from typing import Any, Dict

import streamlit as st

from src.database import CyberDatabase
from src.seed_data import TRACKS
from src.srs import get_card_status, is_due


def _compute_streak(activity_map: Dict[str, Dict[str, Any]]) -> int:
    streak = 0
    cursor = date.today()
    while True:
        d_str = cursor.isoformat()
        entry = activity_map.get(d_str)
        if entry and (entry.get("cards_reviewed", 0) > 0 or entry.get("minutes_studied", 0) >= 1):
            streak += 1
            cursor -= timedelta(days=1)
        else:
            if cursor == date.today():
                cursor -= timedelta(days=1)
                continue
            break
    return streak


def _render_github_calendar(activity_map: Dict[str, Dict[str, Any]], weeks: int = 20):
    """Render an Apple-styled GitHub contribution heatmap (scrollable on mobile)."""
    today = date.today()
    days_since_sunday = (today.weekday() + 1) % 7
    end_sunday = today - timedelta(days=days_since_sunday)
    start_date = end_sunday - timedelta(days=(weeks - 1) * 7)

    active_days = 0
    total_cards = 0
    columns_html = []
    cursor = start_date
    for _ in range(weeks):
        cells = []
        for _ in range(7):
            d_str = cursor.isoformat()
            if cursor > today:
                cells.append('<div class="gh-cell gh-empty"></div>')
            else:
                entry = activity_map.get(d_str, {})
                mins = float(entry.get("minutes_studied", 0))
                cards = int(entry.get("cards_reviewed", 0))
                score = mins + cards * 1.5
                if score > 0:
                    active_days += 1
                    total_cards += cards
                if score == 0:
                    lvl = "gh-0"
                elif score < 10:
                    lvl = "gh-1"
                elif score < 25:
                    lvl = "gh-2"
                elif score < 50:
                    lvl = "gh-3"
                else:
                    lvl = "gh-4"
                title = html.escape(f"{d_str} · {mins:.1f} min · {cards} cards")
                cells.append(f'<div class="gh-cell {lvl}" title="{title}"></div>')
            cursor += timedelta(days=1)
        columns_html.append(f'<div class="gh-col">{"".join(cells)}</div>')

    markup = f"""
    <div class="gh-wrapper">
        <div class="gh-header">
            <span><strong>{active_days}</strong> active days in the last {weeks} weeks</span>
            <span>{total_cards} reviews logged</span>
        </div>
        <div class="gh-grid">
            {"".join(columns_html)}
        </div>
        <div class="gh-legend">
            <span>Less</span>
            <div class="gh-cell gh-0"></div>
            <div class="gh-cell gh-1"></div>
            <div class="gh-cell gh-2"></div>
            <div class="gh-cell gh-3"></div>
            <div class="gh-cell gh-4"></div>
            <span>More</span>
        </div>
    </div>
    """
    st.markdown(markup, unsafe_allow_html=True)


def render_dashboard(db: CyberDatabase):
    cards = db.get_cards()
    activity_list = db.get_all_activity()
    activity_map = {a["log_date"]: a for a in activity_list}

    ojt_str = db.get_setting("ojt_start_date", (date.today() + timedelta(days=60)).isoformat())
    try:
        ojt_date = date.fromisoformat(ojt_str)
    except ValueError:
        ojt_date = date.today() + timedelta(days=60)
    days_left = max(0, (ojt_date - date.today()).days)

    today_str = date.today().isoformat()
    today_act = activity_map.get(today_str, {})
    mins_today = float(today_act.get("minutes_studied", 0))
    total_mins = sum(float(a.get("minutes_studied", 0)) for a in activity_list)
    due_count = sum(1 for c in cards if is_due(c, today_str))
    mastered_count = sum(1 for c in cards if get_card_status(c) in ("Review", "Mastered"))
    mastery_pct = int((mastered_count / len(cards)) * 100) if cards else 0
    streak = _compute_streak(activity_map)

    # Responsive 4-col (desktop) / 2x2 (phone) Apple KPI Cards
    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">OJT Countdown</div>
                <div class="kpi-value">{days_left}d</div>
                <div class="kpi-sub">Target {ojt_date.strftime("%b %d")}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Study Streak</div>
                <div class="kpi-value">{streak}d</div>
                <div class="kpi-sub">Daily consistency</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Time Studied</div>
                <div class="kpi-value">{mins_today:.0f}m</div>
                <div class="kpi-sub">{total_mins/60:.1f} hrs total</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Readiness</div>
                <div class="kpi-value">{mastery_pct}%</div>
                <div class="kpi-sub">{due_count} cards due today</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">Activity Calendar</div>', unsafe_allow_html=True)
    _render_github_calendar(activity_map, weeks=20)

    st.markdown('<div class="section-title">Track Mastery</div>', unsafe_allow_html=True)
    for track in TRACKS:
        t_cards = [c for c in cards if c["track"] == track]
        if not t_cards:
            continue
        t_mastered = sum(1 for c in t_cards if get_card_status(c) in ("Review", "Mastered"))
        t_due = sum(1 for c in t_cards if is_due(c, today_str))
        pct = int((t_mastered / len(t_cards)) * 100)
        st.markdown(
            f"""
            <div class="track-row">
                <div class="track-row-top">
                    <span>{html.escape(track)}</span>
                    <span class="track-row-meta">{t_mastered}/{len(t_cards)} mastered · {t_due} due</span>
                </div>
                <div class="track-bar-bg">
                    <div class="track-bar-fill" style="width: {pct}%;"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">8-Week OJT Roadmap</div>', unsafe_allow_html=True)
    roadmap = db.get_roadmap()
    if roadmap:
        done_count = sum(1 for r in roadmap if r["completed"])
        st.caption(f"{done_count} of {len(roadmap)} milestones completed")
        for week in range(1, 9):
            w_items = [r for r in roadmap if r["week_num"] == week]
            if not w_items:
                continue
            w_done = sum(1 for r in w_items if r["completed"])
            with st.expander(f"Week {week} · {w_done}/{len(w_items)} done", expanded=(w_done < len(w_items) and week == 1)):
                for item in w_items:
                    checked = st.checkbox(
                        f"{item['title']}  ·  `{item['track']}`",
                        value=bool(item["completed"]),
                        key=f"rm_{item['milestone_id']}",
                    )
                    if checked != bool(item["completed"]):
                        db.toggle_milestone(item["milestone_id"], checked)
                        st.rerun()

    with st.expander("Target OJT Date"):
        new_date = st.date_input("OJT Start Date", value=ojt_date)
        if st.button("Update Date", type="primary"):
            db.set_setting("ojt_start_date", new_date.isoformat())
            st.success("OJT date updated.")
            st.rerun()
