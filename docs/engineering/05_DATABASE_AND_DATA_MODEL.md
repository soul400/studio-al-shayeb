# 05 — Database and Data Model Reference

## 1. Database Locations & WAL Configuration

- **Development Mode:** `backend/data/studio_alshayeb.db` (configured via `DB_PATH` in `backend/app/config.py`).
- **Installed Windows Desktop App:** `%APPDATA%\studio-alshayeb\data\studio_alshayeb.db` (set explicitly by `electron/main.js` via `app.getPath('userData')` so the database is writable and survives upgrades).
- **SQLite Pragmas (`backend/app/db.py`):**
  - `PRAGMA journal_mode=WAL;`
  - `PRAGMA synchronous=NORMAL;`
  - `PRAGMA foreign_keys=ON;`

## 2. Tables & Relationships

See [Database ERD](diagrams/04_database_erd.mmd).

| Table | Primary Key | Key Columns & Constraints |
| :--- | :--- | :--- |
| `competitors` | `id` | `handle` (`UNIQUE`), `display_name_ar`, `league_tier` (`'A1'`), `region` (`'MENA'`), `is_authorized_source` |
| `ranking_snapshots` | `id` | `board_type` (`'MENA_HOURLY'` \| `'A1_LEAGUE'`), `slot_hour_utc`, `observed_at_utc`, `entered_at_utc`, `source_type` (`'MANUAL'` \| `'API_VERIFIED'`), `verification_status` (`'VERIFIED'` \| `'MANUAL_VERIFIED'` \| `'UNVERIFIED'`), `revision`, `is_current`; indexed by `idx_snapshots_board_current` |
| `ranking_entries` | `id` | `snapshot_id` (FK -> `ranking_snapshots.id` CASCADE), `competitor_id` (FK -> `competitors.id` RESTRICT), `rank` (`>=1`), `score` (`>=0`), `prev_rank`, `rank_delta`, `score_delta`; `UNIQUE(snapshot_id, rank)`, `UNIQUE(snapshot_id, competitor_id)` |
| `ranking_audit_log` | `id` | `snapshot_id` (FK CASCADE), `action`, `reason`, `diff_json`, `actor`, `created_at_utc` |
| `arena_slots` | `slot_index` (`1..4`) | `handle`, `display_name_ar`, `source_mode`, `obs_input_name`, `stream_url`, `is_authorized`, `is_active`, `muted`, `volume_db`, `status`, `last_error` |
| `matches` | `id` | `title_ar`, `mode` (`'1V1'` \| `'4WAY'`), `status` (`'UPCOMING'` \| `'LIVE'` \| `'FINISHED'`), `competitor_ids_json`, `scores_json`, `timer_seconds` |
| `match_notes` | `id` | `match_id` (FK -> `matches.id` CASCADE), `author`, `note_text`, `created_at_utc` |
| `analyst_alerts` | `id` | `severity`, `event_type`, `headline_ar`, `body_ar`, `commentary_ar`, `source_origin`, `evidence_ref`, `acknowledged` |
| `overlay_states` | `overlay_key` | `visible`, `payload_json`, `updated_at_utc` |

## 3. Timestamp Semantics (`observed_at_utc` vs `entered_at_utc`)

- **`observed_at_utc`:** The real-world time the operator observed the ranking on TikTok LIVE. Freshness (`compute_freshness()`) is calculated against `observed_at_utc` (`> 65` minutes for `MENA_HOURLY`, `> 24` hours for `A1_LEAGUE` marks `is_stale = True`).
- **`entered_at_utc`:** The system UTC timestamp when the operator submitted the snapshot into SQLite. Separating the two prevents delayed manual entry from falsely appearing fresh.

## 4. Additive Migration Strategy

`init_db()` runs idempotent `ALTER TABLE` statements wrapped in `try/except sqlite3.OperationalError` for backward-compatible column additions on existing local `.db` files.
