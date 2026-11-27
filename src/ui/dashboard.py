"""Dashboard: OJT countdown, time tracker stats, GitHub-style activity calendar, and 8-week roadmap."""

from datetime import date, timedelta
from typing import Any, Dict, List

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


def _render_github_calendar(activity_map: Dict[str, Dict[str, Any]], weeks: int = 16):
    """Render a clean GitHub-style contribution heatmap (scrollable on mobile)."""
    today = date.today()
    # Align start to Sunday of (weeks - 1) weeks ago
    days_since_sunday = (today.weekday() + 1) % 7
    end_sunday = today - timedelta(days=days_since_sunday)
    start_date = end_sunday - timedelta(days=(weeks - 1) * 7)

    columns_html = []
    cursor = start_date
    for _ in range(weeks):
        cells = []
        for _ in range(7):
            d_str = cursor.isoformat()
            if cursor > today:
                cells.append('<div class="gh-cell gh-empty" title=""></div>')
            else:
                entry = activity_map.get(d_str, {})
                mins = float(entry.get("minutes_studied", 0))
                cards = int(entry.get("cards_reviewed", 0))
                score = mins + cards * 1.5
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
                title = f"{d_str}: {mins:.1f} min, {cards} cards"
                cells.append(f'<div class="gh-cell {lvl}" title="{title}"></div>')
            cursor += timedelta(days=1)
        columns_html.append(f'<div class="gh-col">{"".join(cells)}</div>')

    html = f"""
    <div class="gh-wrapper">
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
    st.markdown(html, unsafe_allow_html=True)


def render_dashboard(db: CyberDatabase):
    st.subheader("📊 OJT Readiness Dashboard")

    cards = db.get_cards()
    activity_list = db.get_all_activity()
    activity_map = {a["log_date"]: a for a in activity_list}

    # OJT Countdown
    ojt_str = db.get_setting("ojt_start_date", (date.today() + timedelta(days=60)).isoformat())
    try:
        ojt_date = date.fromisoformat(ojt_str)
    except ValueError:
        ojt_date = date.today() + timedelta(days=60)
    days_left = max(0, (ojt_date - date.today()).days)

    # Metrics
    today_str = date.today().isoformat()
    today_act = activity_map.get(today_str, {})
    mins_today = float(today_act.get("minutes_studied", 0))
    total_mins = sum(float(a.get("minutes_studied", 0)) for a in activity_list)
    due_count = sum(1 for c in cards if is_due(c, today_str))
    mastered_count = sum(1 for c in cards if get_card_status(c) in ("Review", "Mastered"))
    mastery_pct = int((mastered_count / len(cards)) * 100) if cards else 0
    streak = _compute_streak(activity_map)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("⏳ OJT Countdown", f"{days_left} days")
    c2.metric("🔥 Study Streak", f"{streak} days")
    c3.metric("⏱️ Today / Total", f"{mins_today:.0f}m / {total_mins/60:.1f}h")
    c4.metric("🧠 Due / Mastery", f"{due_count} due ({mastery_pct}%)")

    # GitHub-style Activity Calendar
    st.markdown("### 📅 Study Activity Calendar")
    _render_github_calendar(activity_map, weeks=16)

    # Track Mastery Breakdown
    st.markdown("### 🛡️ Track Readiness")
    for track in TRACKS:
        t_cards = [c for c in cards if c["track"] == track]
        if not t_cards:
            continue
        t_mastered = sum(1 for c in t_cards if get_card_status(c) in ("Review", "Mastered"))
        t_due = sum(1 for c in t_cards if is_due(c, today_str))
        pct = t_mastered / len(t_cards)
        st.write(f"**{track}** — {t_mastered}/{len(t_cards)} mastered · {t_due} due")
        st.progress(pct)

    # 8-Week OJT Roadmap
    st.markdown("### 🗺️ 8-Week OJT Study Roadmap")
    roadmap = db.get_roadmap()
    if roadmap:
        done_count = sum(1 for r in roadmap if r["completed"])
        st.caption(f"Completed {done_count} of {len(roadmap)} milestones")
        for week in range(1, 9):
            w_items = [r for r in roadmap if r["week_num"] == week]
            if not w_items:
                continue
            w_done = sum(1 for r in w_items if r["completed"])
            with st.expander(f"Week {week} ({w_done}/{len(w_items)} done)", expanded=(w_done < len(w_items) and week <= 2)):
                for item in w_items:
                    checked = st.checkbox(
                        f"[{item['track']}] {item['title']}",
                        value=bool(item["completed"]),
                        key=f"rm_{item['milestone_id']}",
                    )
                    if checked != bool(item["completed"]):
                        db.toggle_milestone(item["milestone_id"], checked)
                        st.rerun()

    # OJT Date Setting
    with st.expander("⚙️ OJT Target Date"):
        new_date = st.date_input("OJT Start Date", value=ojt_date)
        if st.button("Save OJT Date"):
            db.set_setting("ojt_start_date", new_date.isoformat())
            st.success("OJT date updated!")
            st.rerun()
