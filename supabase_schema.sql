-- Run this in your Supabase project's SQL Editor to enable cloud sync.

CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY,
    track TEXT NOT NULL,
    card_type TEXT NOT NULL, -- 'flashcard', 'cloze', 'quiz', 'command'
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
    log_date TEXT PRIMARY KEY, -- YYYY-MM-DD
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
