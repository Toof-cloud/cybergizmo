"""Unified database layer for CyberGizmo: Supabase (cloud) with automatic SQLite fallback."""

import json
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "cybergizmo.db"


def _get_supabase_client():
    """Return a Supabase client if credentials are configured in st.secrets, else None."""
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")
        if url and key and "your-project-id" not in url:
            from supabase import create_client
            return create_client(url, key)
    except Exception:
        pass
    return None


class CyberDatabase:
    """Handles all persistence for cards, activity logs, roadmap, and settings."""

    def __init__(self):
        self.sb = _get_supabase_client()
        self.mode = "Supabase Cloud" if self.sb is not None else "Local SQLite"
        if self.sb is None:
            self._init_sqlite()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self):
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS cards (
                    id TEXT PRIMARY KEY,
                    track TEXT NOT NULL,
                    card_type TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    explanation TEXT DEFAULT '',
                    options_json TEXT DEFAULT '[]',
                    tags TEXT DEFAULT '',
                    ease_factor REAL DEFAULT 2.5,
                    interval_days INTEGER DEFAULT 0,
                    repetitions INTEGER DEFAULT 0,
                    lapses INTEGER DEFAULT 0,
                    next_review TEXT NOT NULL,
                    last_reviewed TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS activity_logs (
                    log_date TEXT PRIMARY KEY,
                    minutes_studied REAL DEFAULT 0,
                    cards_reviewed INTEGER DEFAULT 0,
                    quizzes_completed INTEGER DEFAULT 0,
                    drills_completed INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS roadmap_progress (
                    milestone_id TEXT PRIMARY KEY,
                    week_num INTEGER NOT NULL,
                    track TEXT NOT NULL,
                    title TEXT NOT NULL,
                    completed INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    # ---------------- SEEDING ----------------
    def ensure_seeded(self, seed_cards: List[Dict[str, Any]], seed_roadmap: List[Dict[str, Any]]):
        """Seed initial cards and 8-week roadmap if the database is empty."""
        existing_cards = self.get_cards()
        if not existing_cards:
            today = date.today().isoformat()
            now = datetime.now().isoformat(timespec="seconds")
            rows = []
            for c in seed_cards:
                rows.append({
                    "id": c.get("id") or str(uuid.uuid4()),
                    "track": c["track"],
                    "card_type": c["card_type"],
                    "prompt": c["prompt"],
                    "answer": c["answer"],
                    "explanation": c.get("explanation", ""),
                    "options_json": json.dumps(c.get("options", [])),
                    "tags": c.get("tags", ""),
                    "ease_factor": 2.5,
                    "interval_days": 0,
                    "repetitions": 0,
                    "lapses": 0,
                    "next_review": today,
                    "last_reviewed": "",
                    "created_at": now,
                })
            self.bulk_insert_cards(rows)

        existing_roadmap = self.get_roadmap()
        if not existing_roadmap:
            if self.sb is not None:
                self.sb.table("roadmap_progress").upsert(seed_roadmap).execute()
            else:
                with self._conn() as conn:
                    conn.executemany(
                        """
                        INSERT OR IGNORE INTO roadmap_progress (milestone_id, week_num, track, title, completed)
                        VALUES (:milestone_id, :week_num, :track, :title, :completed)
                        """,
                        seed_roadmap,
                    )

        if not self.get_setting("ojt_start_date"):
            default_ojt = (date.today() + timedelta(days=60)).isoformat()
            self.set_setting("ojt_start_date", default_ojt)

    # ---------------- CARDS ----------------
    def get_cards(self, track: Optional[str] = None, card_type: Optional[str] = None) -> List[Dict[str, Any]]:
        if self.sb is not None:
            q = self.sb.table("cards").select("*")
            if track and track != "All":
                q = q.eq("track", track)
            if card_type and card_type != "All":
                q = q.eq("card_type", card_type)
            res = q.execute()
            return res.data or []
        else:
            sql = "SELECT * FROM cards WHERE 1=1"
            params: List[Any] = []
            if track and track != "All":
                sql += " AND track = ?"
                params.append(track)
            if card_type and card_type != "All":
                sql += " AND card_type = ?"
                params.append(card_type)
            with self._conn() as conn:
                rows = conn.execute(sql, params).fetchall()
                return [dict(r) for r in rows]

    def add_card(self, card: Dict[str, Any]) -> str:
        card_id = card.get("id") or str(uuid.uuid4())
        row = {
            "id": card_id,
            "track": card["track"],
            "card_type": card["card_type"],
            "prompt": card["prompt"],
            "answer": card["answer"],
            "explanation": card.get("explanation", ""),
            "options_json": json.dumps(card.get("options", [])) if isinstance(card.get("options"), list) else card.get("options_json", "[]"),
            "tags": card.get("tags", ""),
            "ease_factor": float(card.get("ease_factor", 2.5)),
            "interval_days": int(card.get("interval_days", 0)),
            "repetitions": int(card.get("repetitions", 0)),
            "lapses": int(card.get("lapses", 0)),
            "next_review": card.get("next_review", date.today().isoformat()),
            "last_reviewed": card.get("last_reviewed", ""),
            "created_at": card.get("created_at", datetime.now().isoformat(timespec="seconds")),
        }
        self.bulk_insert_cards([row])
        return card_id

    def bulk_insert_cards(self, rows: List[Dict[str, Any]]):
        if not rows:
            return
        if self.sb is not None:
            self.sb.table("cards").upsert(rows).execute()
        else:
            with self._conn() as conn:
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO cards (
                        id, track, card_type, prompt, answer, explanation,
                        options_json, tags, ease_factor, interval_days,
                        repetitions, lapses, next_review, last_reviewed, created_at
                    ) VALUES (
                        :id, :track, :card_type, :prompt, :answer, :explanation,
                        :options_json, :tags, :ease_factor, :interval_days,
                        :repetitions, :lapses, :next_review, :last_reviewed, :created_at
                    )
                    """,
                    rows,
                )

    def update_card_srs(self, card_id: str, srs_data: Dict[str, Any]):
        if self.sb is not None:
            self.sb.table("cards").update(srs_data).eq("id", card_id).execute()
        else:
            with self._conn() as conn:
                conn.execute(
                    """
                    UPDATE cards
                    SET ease_factor = :ease_factor,
                        interval_days = :interval_days,
                        repetitions = :repetitions,
                        lapses = :lapses,
                        next_review = :next_review,
                        last_reviewed = :last_reviewed
                    WHERE id = :id
                    """,
                    {**srs_data, "id": card_id},
                )

    def delete_card(self, card_id: str):
        if self.sb is not None:
            self.sb.table("cards").delete().eq("id", card_id).execute()
        else:
            with self._conn() as conn:
                conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))

    # ---------------- ACTIVITY & TIME TRACKING ----------------
    def log_activity(
        self,
        minutes: float = 0.0,
        cards: int = 0,
        quizzes: int = 0,
        drills: int = 0,
        log_date: Optional[str] = None,
    ):
        d = log_date or date.today().isoformat()
        existing = self.get_activity_for_date(d)
        updated = {
            "log_date": d,
            "minutes_studied": round(float(existing.get("minutes_studied", 0)) + minutes, 2),
            "cards_reviewed": int(existing.get("cards_reviewed", 0)) + cards,
            "quizzes_completed": int(existing.get("quizzes_completed", 0)) + quizzes,
            "drills_completed": int(existing.get("drills_completed", 0)) + drills,
        }
        if self.sb is not None:
            self.sb.table("activity_logs").upsert(updated).execute()
        else:
            with self._conn() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO activity_logs
                    (log_date, minutes_studied, cards_reviewed, quizzes_completed, drills_completed)
                    VALUES (:log_date, :minutes_studied, :cards_reviewed, :quizzes_completed, :drills_completed)
                    """,
                    updated,
                )

    def get_activity_for_date(self, log_date: str) -> Dict[str, Any]:
        if self.sb is not None:
            res = self.sb.table("activity_logs").select("*").eq("log_date", log_date).execute()
            return res.data[0] if res.data else {}
        else:
            with self._conn() as conn:
                row = conn.execute("SELECT * FROM activity_logs WHERE log_date = ?", (log_date,)).fetchone()
                return dict(row) if row else {}

    def get_all_activity(self) -> List[Dict[str, Any]]:
        if self.sb is not None:
            res = self.sb.table("activity_logs").select("*").order("log_date").execute()
            return res.data or []
        else:
            with self._conn() as conn:
                rows = conn.execute("SELECT * FROM activity_logs ORDER BY log_date ASC").fetchall()
                return [dict(r) for r in rows]

    # ---------------- ROADMAP ----------------
    def get_roadmap(self) -> List[Dict[str, Any]]:
        if self.sb is not None:
            res = self.sb.table("roadmap_progress").select("*").order("week_num").execute()
            return res.data or []
        else:
            with self._conn() as conn:
                rows = conn.execute("SELECT * FROM roadmap_progress ORDER BY week_num ASC, milestone_id ASC").fetchall()
                return [dict(r) for r in rows]

    def toggle_milestone(self, milestone_id: str, completed: bool):
        val = 1 if completed else 0
        if self.sb is not None:
            self.sb.table("roadmap_progress").update({"completed": val}).eq("milestone_id", milestone_id).execute()
        else:
            with self._conn() as conn:
                conn.execute("UPDATE roadmap_progress SET completed = ? WHERE milestone_id = ?", (val, milestone_id))

    # ---------------- SETTINGS & BACKUP ----------------
    def get_setting(self, key: str, default: str = "") -> str:
        if self.sb is not None:
            res = self.sb.table("app_settings").select("*").eq("key", key).execute()
            return res.data[0]["value"] if res.data else default
        else:
            with self._conn() as conn:
                row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
                return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        if self.sb is not None:
            self.sb.table("app_settings").upsert({"key": key, "value": value}).execute()
        else:
            with self._conn() as conn:
                conn.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (key, value))

    def export_backup_json(self) -> str:
        data = {
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "cards": self.get_cards(),
            "activity_logs": self.get_all_activity(),
            "roadmap_progress": self.get_roadmap(),
            "ojt_start_date": self.get_setting("ojt_start_date", ""),
        }
        return json.dumps(data, indent=2)
