# TECHNICAL_ARCHITECTURE.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 0 — System Architecture Specification  
**Target Environment:** Local Windows 10/11 (64-bit) Workstation  
**Architectural Principle:** Local-first, zero cloud dependencies for broadcast control, clean separation between Control Plane, Production Engine (OBS), and Graphics Overlays.

---

## 1. High-Level System Topology

```
+-----------------------------------------------------------------------------------+
|                        WINDOWS PRODUCTION WORKSTATION                             |
|                                                                                   |
|  +-----------------------------+         WebSocket (JSON State & Commands)        |
|  |   ELECTRON DESKTOP SHELL    | <--------------------------------------------+   |
|  |   Next.js (Arabic RTL UI)   |                                              |   |
|  |   Master Control Surface    | -----------------------------------------+   |   |
|  +-----------------------------+                                          |   |   |
|                                                                           v   |   |
|  +----------------------------------------------------------------------------+   |
|  |                   PYTHON + FASTAPI LOCAL ENGINE (127.0.0.1:8765)           |   |
|  |  - OBS Controller (obs-websocket v5 client)                                |   |
|  |  - Ranking Collector (APScheduler hourly jobs -> TikTools / Provider)      |   |
|  |  - Match & Delta Engine (Movement detection, freshness tracking)           |   |
|  |  - AI Analyst Service (Rule engine + optional local LLM e.g. Ollama)       |   |
|  |  - Overlay WebSocket Broadcaster (/ws/overlays)                            |   |
|  +--------------------+----------------------------------+--------------------+   |
|                       |                                  |                        |
|                       v                                  v                        |
|  +-----------------------------+         +------------------------------------+   |
|  |     SQLITE (WAL MODE)       |         |   OBS STUDIO (PRODUCTION ENGINE)   |   |
|  |  - ranking_snapshots        |         |  - obs-websocket v5 (port 4455)    |   |
|  |  - competitors / matches    |         |  - Studio Mode (Preview / Program) |   |
|  |  - operator_notes / alerts  |         |  - 4x LIVE Sources + Audio Mixer   |   |
|  |  - app_config / presets     |         |  - Broadcast Overlays (CEF 1080p)  |   |
|  +-----------------------------+         +-----------------+------------------+   |
|                                                            |                      |
|                       Video (OBS Virtual Cam) + Audio (VB-Cable)                  |
|                       [OR Direct RTMP Stream Key if eligible]                     |
|                                                            |                      |
|                                                            v                      |
|                                          +------------------------------------+   |
|                                          |       TIKTOK LIVE STUDIO           |   |
|                                          |     (Broadcast Destination)        |   |
|                                          +------------------------------------+   |
+-----------------------------------------------------------------------------------+
```

---

## 2. Component Stack Evaluation

| Layer | Technology | Role | Why It Fits (and Guardrails) |
| :--- | :--- | :--- | :--- |
| **Desktop Shell** | **Electron** | Native Windows window management, system tray, single-instance lock, bundled runtime launch. | Mature Windows support. **Guardrail:** Disable background throttling (`backgroundThrottling: false`) so tally indicators and timers stay accurate; bundle static Next.js build (no dev server in production). |
| **Control UI** | **Next.js (TypeScript)** | Arabic RTL (`dir="rtl"`) Master Control Room interface, state store, WebSocket client. | Rapid UI composition with strict TypeScript types. **Guardrail:** Avoid heavy client-side polling; rely on push WebSocket events from FastAPI. |
| **Core Backend** | **Python 3.11+ / FastAPI** | Async orchestrator, OBS WebSocket v5 client, scheduled ranking collector, SQLite persistence, overlay server. | Best ecosystem for async WebSockets, data pipelines, and optional local AI. **Guardrail:** Runs as a managed child process of Electron on `127.0.0.1` only. |
| **Database** | **SQLite (WAL Mode)** | Local persistence for hourly snapshots, matches, notes, config, and alert history. | Zero-config, single-file, supports concurrent reads (UI/overlays) during writes. **Guardrail:** Enable `PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;`. |
| **Production Engine** | **OBS Studio 28+** | Video compositing (1920×1080 @ 30 FPS), Studio Mode, per-source audio mixing, hardware encoding. | Industry-standard local production engine with native `obs-websocket` v5. |
| **Graphics Layer** | **HTML/CSS/JS Overlays** | 1920×1080 transparent Browser Sources loaded directly by OBS from `http://127.0.0.1:8765/overlays/*`. | Offloads all broadcast animation rendering to OBS CEF; zero screen-capture overhead. |

---

## 3. Process & Data Flow Architecture

### 3.1 Control Plane (UI ↔ FastAPI ↔ OBS)
1. **Startup Sequence:**
   - Electron launches -> spawns FastAPI local server -> waits for `/health` -> loads Control UI.
   - FastAPI connects to `ws://127.0.0.1:4455` (`obs-websocket` v5) with configured password.
   - On connection, FastAPI queries `GetSceneList`, `GetStudioModeEnabled`, `GetInputList`, and `GetVirtualCamStatus`, pushing an initial `studio_state` snapshot to the UI.
2. **Scene & Studio Mode Flow:**
   - Operator clicks a scene in the **Scene Deck** -> UI sends `obs.set_preview_scene(scene_name)` -> FastAPI calls `SetPreviewScene`.
   - Operator clicks **CUT / TRANSITION (بث مباشر)** -> FastAPI calls `TriggerStudioModeTransition` -> OBS emits `CurrentProgramSceneChanged` -> UI updates `PROGRAM` tally immediately.
3. **Emergency Broadcast Flow (مشهد الطوارئ):**
   - Operator triggers **EMERGENCY SLATE** -> FastAPI executes a deterministic sequence:
     1. `SetCurrentProgramScene` -> `[SYS] EMERGENCY_SLATE` (bypasses preview).
     2. `SetInputMute` (`inputMuted: true`) on all 4 arena LIVE sources.
     3. Broadcasts `emergency_active: true` to UI and overlays.

### 3.2 Multi-LIVE Source & Audio Architecture
- **4 Arena Slots (`ARENA_SLOT_1` .. `ARENA_SLOT_4`):**
  - Each slot maps to a named OBS Input (e.g., `LIVE_SRC_1`..`4`), either `browser_source` (with `control_audio_via_obs: true`, `fps: 30`) or `window_capture` + `wasapi_process_output_capture`.
  - **Quick Recovery:** Clicking "Refresh Source" in the UI triggers `PressInputPropertiesButton(inputName, "refresh")` for browser sources, or toggles `SetSceneItemEnabled` off/on to force media re-init.
- **Audio Routing to TikTok LIVE Studio:**
  - OBS **Windows Audio Monitoring Device** = `CABLE Input (VB-Audio Virtual Cable)`.
  - Each Arena source + Host Mic is set to `Monitor and Output` (or controlled via Studio Mode) so only the active broadcast mix feeds `CABLE Input`.
  - TikTok LIVE Studio captures `CABLE Output` as its sole audio source.

### 3.3 Ranking & Match Intelligence Flow
1. **Scheduled Collection:**
   - `APScheduler` triggers at `:00` of every hour (plus configurable pre-reset check at `:55`) and on manual operator refresh.
   - Fetches **Arabic/MENA** leaderboard and **A1 League** standings from the configured provider (e.g., TikTools API).
2. **Snapshot & Delta Engine:**
   - Validates payload schema. **If API fails or times out:** retains last valid snapshot, sets `freshness_status = STALE` (or `OFFLINE` after 2+ missed cycles), logs error, and never inserts mock numbers.
   - Compares current snapshot `T` against `T-1` in SQLite:
     - Computes `rank_delta` (`+N`, `-N`, `NEW`).
     - Computes `points_to_next_rank`.
     - Emits structured events (`RANK_SURGE`, `A1_ENTRY`, `TOP_3_SWAP`, `DATA_STALE`) to the UI and AI Analyst.
3. **Overlay Push:**
   - FastAPI pushes updated JSON payloads over `/ws/overlays` to all active OBS Browser Sources (Lower Thirds, Leaderboard, Ticker, Match Scoreboard).

---

## 4. Local SQLite Data Model (Conceptual)

Core tables in `studio_alshayeb.db` (WAL mode):
- `ranking_snapshots` (`id`, `board_type` [`MENA_HOURLY` | `A1_LEAGUE`], `captured_at_utc`, `source_provider`, `freshness_status`, `raw_hash`)
- `ranking_entries` (`id`, `snapshot_id`, `creator_id`, `handle`, `display_name`, `rank`, `prev_rank`, `score`, `tier`, `avatar_url`)
- `competitors` (`id`, `handle`, `display_name`, `league_tier`, `stream_url`, `is_authorized`, `notes`)
- `matches` (`id`, `title`, `status` [`UPCOMING` | `LIVE` | `FINISHED`], `started_at`, `ended_at`, `slot_mapping_json`)
- `match_notes` (`id`, `match_id`, `created_at`, `author`, `note_text`)
- `analyst_alerts` (`id`, `created_at`, `severity`, `event_type`, `headline_ar`, `commentary_ar`, `acknowledged`)
- `broadcast_presets` (`id`, `preset_name`, `obs_scene_map_json`, `graphic_theme_json`)

---

## 5. Broadcast Graphics Overlay Serving

- **URL Pattern:** `http://127.0.0.1:8765/overlays/<graphic_type>`
  - `/overlays/lower-third`
  - `/overlays/leaderboard`
  - `/overlays/scoreboard`
  - `/overlays/ticker`
  - `/overlays/countdown`
- **Behavior:**
  - Fixed `1920×1080` transparent viewport (`background: transparent`).
  - Connects to `ws://127.0.0.1:8765/ws/overlays`.
  - Animations are triggered by explicit operator commands (`SHOW`, `HIDE`, `UPDATE`) from the Control UI—never auto-firing onto `PROGRAM` without operator approval.
  - Includes a **Safe Mode** fallback: if WebSocket disconnects, overlays gracefully hide animated elements rather than showing broken JSON or `undefined` text.
