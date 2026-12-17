# 07 — Six Core Product Modules

## A. Broadcast Control (`BroadcastControlPanel.tsx`, `obs_client.py`)
- **Preview & Program:** Studio Mode toggle (`SetStudioModeEnabled`), `SetPreviewScene`, `SetCurrentProgramScene`, and `TriggerStudioModeTransition`.
- **Emergency Slate:** `POST /api/obs/emergency` cuts OBS immediately to `OBS_EMERGENCY_SCENE` (`[SYS] EMERGENCY_SLATE`), mutes all 4 `arena_slots` in SQLite and OBS, and marks `emergency_active = True`.
- **Virtual Camera & Local Mode:** `ToggleVirtualCam`; when OBS is disconnected, all local modules remain operational and OBS-only controls are clearly disabled.

## B. Multi-LIVE Arena (`MultiLiveArenaPanel.tsx`, `arena.py`)
- **4 Slots (`SRC-1`..`SRC-4`):** Supports Add/Edit (`PUT /api/arena/slots/{idx}`), Clear (`DELETE`), Reorder (`POST /api/arena/slots/reorder`), Lazy Activate/Deactivate (`POST .../activate`, `.../deactivate`), Refresh (`PressInputPropertiesButton("refreshnocache")`), and per-slot Mute & `volume_db` (`-40..0 dB` UI, `-100..26 dB` backend).
- **Replaceable `VideoSourceProvider`s:**
  - `BrowserSourceProvider` (`browser_source`): Sets OBS input URL with `fps: 30, shutdown: True`; sets `about:blank` on deactivate.
  - `WindowCaptureProvider` (`window_capture`): Marks slot ready for external browser + WASAPI audio capture.
  - `FallbackSlateProvider` (`fallback_slate`): Holds non-decoding fallback slate.
  - `SimulatedVideoProvider` (`simulated`): Marks status `SIMULATED` for offline UI testing.
- See [Multi-LIVE Source Lifecycle](diagrams/06_multi_live_source_lifecycle.mmd).

## C. Ranking Center (`RankingCenterTab.tsx`, `rankings.py`)
- **Boards:** `MENA_HOURLY` (stale >65 min) and `A1_LEAGUE` (stale >24h).
- **Entry & Validation:** Manual row editor + bulk paste (`POST /api/rankings/bulk-parse`), rejects duplicate ranks/competitors and negative scores.
- **Snapshots, Deltas & Audit:** Immutable snapshots (`ranking_snapshots`), `rank_delta` / `score_delta` against `T-1`, revision corrections requiring `correction_reason` logged to `ranking_audit_log`, historical snapshot viewer, and 1-click push to `leaderboard` + `ranking-movement` overlays.
- See [Ranking Snapshot Lifecycle](diagrams/07_ranking_snapshot_lifecycle.mmd).

## D. Match Analysis (`MatchAnalysisTab.tsx`, `matches.py`)
- Supports `1V1` and `4WAY` matches, live score adjustments (`+100`, `+1000`, `-100`) and status transitions (`UPCOMING`, `LIVE`, `FINISHED`) via `PATCH /api/matches/{id}`, ranking impact display (`mena_latest`, `a1_latest`), persistent `match_notes`, LIVE event timeline, and 1-click push to `scoreboard` and `match-intro` overlays.

## E. AI Analyst (`AiAnalystTab.tsx`, `matches.py`)
- **Deterministic Engine:** `generate_deterministic_insights()` analyzes stored SQLite snapshots for `DATA_STALE`, `RANK_SURGE` (`>= +2`), `RANK_DROP` (`<= -2`), and `CLOSE_GAP` (`<= 5000`), attaching `evidence_ref` (e.g., `snapshot:1#rank:1`) and Arabic broadcast commentary.
- **Actions:** Acknowledge alerts (`POST /api/analyst/alerts/{id}/ack`) and push commentary directly to the `ticker` overlay.
- **Optional Ollama:** Calls `OLLAMA_URL/api/generate` only when `OLLAMA_ENABLED=true`.
- See [AI Analyst Evidence Flow](diagrams/08_ai_analyst_evidence_flow.mmd).

## F. Broadcast Graphics (`backend/overlays/*.html`)
All 9 overlays render at `1920×1080` with transparent backgrounds, Arabic RTL typography, TV-safe margins, and WebSocket updates via `overlay-client.js` (`/ws/overlays`):

| Overlay Key | URL Path | Purpose & Behavior |
| :--- | :--- | :--- |
| `lower-third` | `/overlays/lower-third.html` | Bottom-right RTL lower third (`title_ar`, `subtitle_ar`, `badge`) |
| `leaderboard` | `/overlays/leaderboard.html` | Top-right 10-row `MENA_HOURLY` / `A1_LEAGUE` table with freshness tag & UTC footer |
| `scoreboard` | `/overlays/scoreboard.html` | Top-center 1v1 scoreboard (`title_ar`, `timer`, 2 competitors) |
| `ticker` | `/overlays/ticker.html` | Bottom Action-Safe continuous RTL breaking news ticker |
| `countdown` | `/overlays/countdown.html` | Fullscreen charcoal/gold countdown slate (`label_ar`, `seconds`, `running`) |
| `live-status` | `/overlays/live-status.html` | Top-left `LIVE` status bug (`slot_label`, `status_ar`) |
| `match-intro` | `/overlays/match-intro.html` | Fullscreen 1v1 matchup intro card (`left_name/meta`, `right_name/meta`) |
| `competitor-intro` | `/overlays/competitor-intro.html` | Bottom-left competitor spotlight card (`tier`, `rank`, `name_ar`, `handle`, `score`) |
| `ranking-movement` | `/overlays/ranking-movement.html` | Top-left rank movers list (`▲`/`▼` deltas) |
