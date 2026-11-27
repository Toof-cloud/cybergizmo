"""SM-2 Spaced Repetition System (SRS) implementation for CyberGizmo."""

from datetime import date, datetime, timedelta
from typing import Dict, Any


# Quality ratings mapped to Gizmo-style buttons
RATING_MAP = {
    "Again": 1,   # Complete blackout / forgot
    "Hard": 3,    # Recalled with serious difficulty
    "Good": 4,    # Recalled after hesitation
    "Easy": 5,    # Instant, effortless recall
}


def calculate_sm2(card: Dict[str, Any], rating_label: str) -> Dict[str, Any]:
    """
    Update card SRS fields using the SM-2 algorithm.
    Returns a dict with updated: ease_factor, interval_days, repetitions,
    lapses, next_review, and last_reviewed.
    """
    quality = RATING_MAP.get(rating_label, 4)
    ease = float(card.get("ease_factor", 2.5))
    interval = int(card.get("interval_days", 0))
    reps = int(card.get("repetitions", 0))
    lapses = int(card.get("lapses", 0))

    if quality < 3:
        reps = 0
        interval = 1
        lapses += 1
    else:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = round(interval * ease)
        reps += 1

        if rating_label == "Easy" and reps == 1:
            interval = 4

    # Update ease factor
    ease = ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    if ease < 1.3:
        ease = 1.3

    today = date.today()
    next_review = (today + timedelta(days=interval)).isoformat()

    return {
        "ease_factor": round(ease, 2),
        "interval_days": interval,
        "repetitions": reps,
        "lapses": lapses,
        "next_review": next_review,
        "last_reviewed": datetime.now().isoformat(timespec="seconds"),
    }


def get_card_status(card: Dict[str, Any]) -> str:
    """Return human-readable mastery status for a card."""
    reps = int(card.get("repetitions", 0))
    interval = int(card.get("interval_days", 0))
    if reps == 0:
        return "New"
    if interval < 7:
        return "Learning"
    if interval < 21:
        return "Review"
    return "Mastered"


def is_due(card: Dict[str, Any], today_str: str | None = None) -> bool:
    """Check if a card is due for review today or earlier."""
    if today_str is None:
        today_str = date.today().isoformat()
    next_rev = str(card.get("next_review", today_str))[:10]
    return next_rev <= today_str
