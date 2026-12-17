"""SQLite WAL persistence layer for STUDIO AL-SHAYEB."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .config import settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: str | None = None) -> None:
    target = Path(db_path or settings.db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(target), timeout=15.0) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS competitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                handle TEXT NOT NULL UNIQUE,
                display_name_ar TEXT NOT NULL,
                league_tier TEXT NOT NULL DEFAULT 'A1',
                region TEXT NOT NULL DEFAULT 'MENA',
                is_authorized_source INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                created_at_utc TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ranking_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_type TEXT NOT NULL CHECK(board_type IN ('MENA_HOURLY', 'A1_LEAGUE')),
                slot_hour_utc TEXT NOT NULL,
                observed_at_utc TEXT NOT NULL,
                entered_at_utc TEXT NOT NULL,
                source_type TEXT NOT NULL CHECK(source_type IN ('MANUAL', 'API_VERIFIED')),
                verification_status TEXT NOT NULL CHECK(verification_status IN ('VERIFIED', 'MANUAL_VERIFIED', 'UNVERIFIED')),
                revision INTEGER NOT NULL DEFAULT 1,
                is_current INTEGER NOT NULL DEFAULT 1,
                entered_by TEXT NOT NULL DEFAULT 'operator',
                notes TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_snapshots_board_current
                ON ranking_snapshots(board_type, is_current, observed_at_utc DESC);

            CREATE TABLE IF NOT EXISTS ranking_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_id INTEGER NOT NULL REFERENCES ranking_snapshots(id) ON DELETE CASCADE,
                competitor_id INTEGER NOT NULL REFERENCES competitors(id) ON DELETE RESTRICT,
                rank INTEGER NOT NULL CHECK(rank >= 1),
                score INTEGER NOT NULL CHECK(score >= 0),
                prev_rank INTEGER,
                rank_delta INTEGER,
                score_delta INTEGER,
                entry_note TEXT NOT NULL DEFAULT '',
                UNIQUE(snapshot_id, rank),
                UNIQUE(snapshot_id, competitor_id)
            );

            CREATE TABLE IF NOT EXISTS ranking_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_id INTEGER NOT NULL REFERENCES ranking_snapshots(id) ON DELETE CASCADE,
                action TEXT NOT NULL,
                reason TEXT NOT NULL,
                diff_json TEXT NOT NULL,
                actor TEXT NOT NULL DEFAULT 'operator',
                created_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS arena_slots (
                slot_index INTEGER PRIMARY KEY CHECK(slot_index BETWEEN 1 AND 4),
                handle TEXT NOT NULL DEFAULT '',
                display_name_ar TEXT NOT NULL DEFAULT '',
                source_mode TEXT NOT NULL DEFAULT 'browser_source'
                    CHECK(source_mode IN ('browser_source', 'window_capture', 'fallback_slate', 'simulated')),
                obs_input_name TEXT NOT NULL DEFAULT '',
                stream_url TEXT NOT NULL DEFAULT '',
                is_authorized INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 0,
                muted INTEGER NOT NULL DEFAULT 1,
                volume_db REAL NOT NULL DEFAULT 0.0,
                status TEXT NOT NULL DEFAULT 'OFFLINE'
                    CHECK(status IN ('CONNECTED', 'BUFFERING', 'FALLBACK', 'BLOCKED', 'SIMULATED', 'OFFLINE')),
                last_error TEXT NOT NULL DEFAULT '',
                updated_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_ar TEXT NOT NULL,
                mode TEXT NOT NULL CHECK(mode IN ('1V1', '4WAY')),
                status TEXT NOT NULL DEFAULT 'UPCOMING' CHECK(status IN ('UPCOMING', 'LIVE', 'FINISHED')),
                competitor_ids_json TEXT NOT NULL DEFAULT '[]',
                scores_json TEXT NOT NULL DEFAULT '{}',
                timer_seconds INTEGER NOT NULL DEFAULT 0,
                started_at_utc TEXT,
                ended_at_utc TEXT,
                created_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS match_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_id INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
                author TEXT NOT NULL DEFAULT 'operator',
                note_text TEXT NOT NULL,
                created_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analyst_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                severity TEXT NOT NULL CHECK(severity IN ('INFO', 'HIGHLIGHT', 'WARNING', 'CRITICAL')),
                event_type TEXT NOT NULL,
                headline_ar TEXT NOT NULL,
                body_ar TEXT NOT NULL,
                commentary_ar TEXT NOT NULL DEFAULT '',
                source_origin TEXT NOT NULL,
                evidence_ref TEXT NOT NULL DEFAULT '',
                created_at_utc TEXT NOT NULL,
                acknowledged INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS overlay_states (
                overlay_key TEXT PRIMARY KEY,
                visible INTEGER NOT NULL DEFAULT 0,
                payload_json TEXT NOT NULL DEFAULT '{}',
                updated_at_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS local_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL
            );
            """
        )

        # Safe additive migrations for existing local SQLite databases
        for stmt in (
            "ALTER TABLE arena_slots ADD COLUMN is_active INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE matches ADD COLUMN scores_json TEXT NOT NULL DEFAULT '{}'",
            "ALTER TABLE matches ADD COLUMN timer_seconds INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE analyst_alerts ADD COLUMN evidence_ref TEXT NOT NULL DEFAULT ''",
        ):
            try:
                conn.execute(stmt)
            except sqlite3.OperationalError:
                pass

        # Seed default 4 Arena slots if empty
        now = utc_now_iso()
        for idx in range(1, 5):
            conn.execute(
                """
                INSERT OR IGNORE INTO arena_slots (
                    slot_index, handle, display_name_ar, source_mode, obs_input_name,
                    stream_url, is_authorized, is_active, muted, volume_db, status, last_error, updated_at_utc
                ) VALUES (?, '', ?, 'browser_source', ?, '', 0, 0, 1, 0.0, 'OFFLINE', '', ?)
                """,
                (idx, f"المصدر {idx}", f"LIVE_SRC_{idx}", now),
            )

        # Seed default overlay states (all 9 broadcast graphics)
        default_overlays = [
            ("lower-third", '{"title_ar": "ستديو الشايب", "subtitle_ar": "البث التحليلي المباشر", "badge": "LIVE"}'),
            ("leaderboard", '{"board_type": "MENA_HOURLY", "title_ar": "تصنيف السيرفر العربي — الساعة الحالية", "entries": []}'),
            ("scoreboard", '{"title_ar": "مواجهة مباشرة", "competitors": [], "timer": "00:00"}'),
            ("ticker", '{"items": ["أهلاً بكم في ستديو الشايب — غرفة التحكم الرئيسية"]}'),
            ("countdown", '{"label_ar": "يبدأ البث قريباً", "seconds": 300, "running": false}'),
            ("live-status", '{"status_ar": "بث تحليلي مباشر", "slot_label": "LIVE"}'),
            ("match-intro", '{"title_ar": "مواجهة القمة", "subtitle_ar": "دوري A1 — السيرفر العربي", "left_name": "المنافس ١", "left_meta": "A1 | #01", "right_name": "المنافس ٢", "right_meta": "A1 | #02"}'),
            ("competitor-intro", '{"name_ar": "المتسابق", "handle": "@competitor", "tier": "A1", "rank": 1, "score": 0, "note_ar": "متصدر الترتيب"}'),
            ("ranking-movement", '{"board_label": "السيرفر العربي", "items": []}'),
        ]
        for key, payload in default_overlays:
            conn.execute(
                """
                INSERT OR IGNORE INTO overlay_states (overlay_key, visible, payload_json, updated_at_utc)
                VALUES (?, 0, ?, ?)
                """,
                (key, payload, now),
            )
        conn.commit()


@contextmanager
def get_conn(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    target = db_path or settings.db_path
    conn = sqlite3.connect(target, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
    finally:
        conn.close()
