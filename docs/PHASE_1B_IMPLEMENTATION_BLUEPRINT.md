# PHASE_1B_IMPLEMENTATION_BLUEPRINT.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 1B — Planning Gate (Free-First Architecture)  
**Date:** 2026-12-08  
**Status:** Blueprint Only — No Production Code Written  
**Repo Baseline:** Greenfield (`docs/` + `phase_1a_spike/` only; no `app/`, `backend/`, or `package.json` exists yet).

---

## A. Product Scope (Free-First MVP)

### Included in Phase 1B MVP
1. **Local Windows Desktop Shell & Arabic RTL MCR UI** (`Electron + Next.js` static/local build) strictly adhering to `VISUAL_DESIGN_DIRECTION.md` (Charcoal Black `#0B0D10`/`#13161B`, Refined Gold `#C9A24D`, Crisp White `#F5F6F8`, Tally Red/Green/Amber).
2. **OBS Studio Control Plane (`obs-websocket` v5):** Studio Mode (`Preview`/`Program`), scene switching, Emergency Broadcast Slate + global mute, per-source audio mute/volume/monitoring, and Browser Source refresh.
3. **Multi-LIVE Arena (4 Slots):** Slot configuration for up to 4 authorized sources (OBS Browser Source or Window/WASAPI Capture), per-slot audio fader/mute, health state, quick promote-to-Program, and manual reconnect.
4. **Free-First Ranking Center:** Manual entry & hourly update workflow for **MENA Hourly** and **A1 League** rankings, competitor registry, immutable snapshots, delta calculation, duplicate/validation guards, and audit log.
5. **Match Analysis:** 1v1 / 4-way match tracking, competitor comparison from Ranking Center snapshots, and persistent operator notes.
6. **AI Analyst (Deterministic Core + Optional Local LLM):** Rule-based event alerts (rank surges, A1 movements, stale data) + Arabic commentary templates; optional Ollama hook (disabled by default).
7. **Broadcast Graphics (1920×1080 OBS Overlays):** Lower Third, Leaderboard, Match Scoreboard, Breaking News Ticker, and Countdown served locally over WebSocket to OBS Browser Sources.
8. **Replaceable LIVE Event Adapter:** `Simulation Mode` (clearly tagged `[SIMULATED]`) + optional `EulerStreamCommunityProvider` (off by default until live smoke test).

### Explicitly Excluded from Phase 1B
- Paid API integrations (TikTools Pro/Ultra, EulerStream Business/Catalog) or credit-card trials.
- Automated scraping, CAPTCHA solving, or auth/anti-bot bypasses.
- Cloud databases, remote multi-user auth, or SaaS billing.
- Automated "Go Live" control of TikTok LIVE Studio (no public API exists).
- Mandatory local LLM execution (must not consume GPU/VRAM unless explicitly enabled).

---

## B. Ranking Center Specification (Manual-First + Future-Ready)

1. **Competitor Management:** Local `competitors` registry (`handle` unique normalized lowercase, `display_name_ar`, `league_tier` [`A1`–`D5`], `region` [`MENA`], `is_authorized_source`, `notes`).
2. **Manual MENA Hourly & A1 League Entry:**
   - Structured batch entry grid (Rank `#1`–`#N`, Competitor lookup/quick-add, Score/Diamonds, optional Note) with keyboard-first RTL navigation and paste/CSV-row support.
   - Supports two independent board types: `MENA_HOURLY` and `A1_LEAGUE`.
3. **Hourly Update Workflow & Historical Snapshots:**
   - Every publish creates an immutable `ranking_snapshots` record (`id`, `board_type`, `slot_hour_utc`, `captured_at_utc`, `source_type`, `verification_status`, `entered_by`) and child `ranking_entries` rows.
   - Delta engine compares snapshot `T` against `T-1` (`rank_delta`, `score_delta`, `NEW` entry detection, gap to next rank).
4. **Validation & Duplicate Prevention:**
   - Reject duplicate `rank` numbers or duplicate `competitor_id` within the same snapshot.
   - Reject negative scores; warn (with explicit operator override) if a score decreases within the same hourly window or jumps implausibly.
   - Enforce `slot_hour_utc` uniqueness per `board_type` unless explicitly creating a **Correction Revision**.
5. **Correction & Audit History:**
   - Published snapshots are **never silently overwritten**. Corrections create a new revision or append a `ranking_audit_log` entry (`snapshot_id`, `entry_id`, `field_changed`, `old_value`, `new_value`, `reason`, `edited_at_utc`).
6. **Data Provenance & Freshness Badges (Mandatory in UI & Overlays):**
   - `MANUAL` (Amber/Gold tag `إدخال يدوي`): Manually entered by operator; displays exact `captured_at` timestamp.
   - `API_VERIFIED` (Green tag `بيانات موثقة`): Reserved for future verified provider adapter payloads.
   - `STALE` (Amber warning `بيانات قديمة`): Automatically triggered when snapshot age exceeds `65 minutes` (`MENA_HOURLY`) or `24 hours` (`A1_LEAGUE`).

---

## C. LIVE Events Architecture (Replaceable Adapter)

1. **Provider Interface (`LiveEventProvider` in Python):**
   - Abstract contract emitting normalized internal events (`LiveCommentEvent`, `LiveGiftEvent`, `LiveLikeEvent`, `LiveShareEvent`, `LiveViewerCountEvent`, `ProviderHealthEvent`).
   - Core modules (Match Analysis, AI Analyst, Overlays) consume **only** normalized internal events—never provider-specific schemas.
2. **Phase 1B Implementations:**
   - `NullProvider`: Default idle state when no LIVE event stream is active.
   - `SimulatedEventProvider` (**Simulation Mode**): Emits deterministic/rehearsable Arabic test events for UI & overlay QA. **Mandatory Rule:** Every simulated event carries `is_simulated: true` and displays a persistent `[SIMULATED / وضع المحاكاة]` indicator so rehearsal data is never mistaken for live broadcast telemetry.
   - `EulerStreamCommunityProvider` (**Optional / Disabled by Default**): Wraps `TikTokLive` / `EulerApiSdk` within Community limits (`2,500 req/day`, `25 WS`).
3. **Acceptance Conditions to Enable Real EulerStream Community Events:**
   - Project owner supplies an authorized creator `@handle` and free EulerStream Community API key (stored in local `.env`, never committed).
   - Live smoke test passes against that authorized stream: connects cleanly, receives real `comment`/`gift`/`like`/`share` events, handles disconnect/reconnect without crashing FastAPI, and does not exceed Community rate limits.
   - *(Current Status: **NOT VERIFIED** — no authorized stream tested yet.)*

---

## D. Application Architecture Confirmation

The Phase 0 stack (**Electron + Next.js TypeScript + Python FastAPI + SQLite WAL + `obs-websocket` v5**) is **confirmed** for the greenfield repository, with **three Phase 1A hardware-driven refinements**:

1. **16 GB RAM Conservation (Critical from `PHASE_1A_HARDWARE_PROFILE.md`):**
   - Baseline Windows usage was `14.28 / 15.71 GB`. Phase 1B **must** build Next.js as a **static export** (`output: 'export'`) served by Electron/FastAPI—eliminating a separate Node.js Next.js dev/prod server process.
   - Avoid spawning heavy headless browsers inside Python; keep FastAPI memory footprint minimal.
2. **OBS Overlay Offloading:**
   - Broadcast Graphics run as lightweight vanilla/React HTML+WS pages served by FastAPI (`http://127.0.0.1:8765/overlays/*`) directly into OBS Browser Sources at `30 FPS` with `"Shutdown source when not visible"` enabled.
3. **Repository Layout (Greenfield):**
   - `backend/` — Python 3.11+ FastAPI app, SQLite WAL layer, OBS WebSocket v5 client, Ranking/Match/Analyst engines, `LiveEventProvider` adapters, and `/overlays/*` static assets.
   - `frontend/` — Next.js (TypeScript, `dir="rtl"`, static export) MCR Control Surface.
   - `electron/` — Thin Windows shell spawning `backend` and loading `frontend` build.
   - `phase_1a_spike/` — Preserved/archived separately from production `backend/`.

---

## E. Module Integration (Minimum Viable Contracts)

| Module | Minimum Phase 1B Integration |
| :--- | :--- |
| **1. Broadcast Control** | Connects to `obs-websocket` v5 (`127.0.0.1:4455`), syncs `Preview`/`Program` scenes, triggers `TriggerStudioModeTransition`, and executes `EMERGENCY_SLATE` (instant scene cut + mute all 4 arena inputs). |
| **2. Multi-LIVE Arena** | Maps Slots `1`–`4` to OBS Input names; reads/sets `SetInputMute` & `SetInputVolume`; triggers `PressInputPropertiesButton("refresh")` for recovery; promotes selected slot to `Preview` or `Program`. |
| **3. Ranking Center** | Publishes `MENA_HOURLY` & `A1_LEAGUE` snapshots to SQLite WAL; emits `ranking_updated` and `freshness_changed` events over FastAPI WebSocket to UI, AI Analyst, and Overlays. |
| **4. Match Analysis** | Binds 2 or 4 competitors from `competitors` table to active Arena slots; pulls latest ranks/deltas from Ranking Center; persists `match_notes` in SQLite; pushes active match state to Scoreboard overlay. |
| **5. AI Analyst** | Consumes `ranking_updated` + `LiveEventProvider` events; runs deterministic Arabic rules (e.g., top-3 swap, A1 entry, stale warning) to populate alert feed & commentary prompts; optional local Ollama endpoint behind a toggle. |
| **6. Broadcast Graphics** | 5 OBS Browser Sources (`lower-third`, `leaderboard`, `scoreboard`, `ticker`, `countdown`) subscribing to `ws://127.0.0.1:8765/ws/overlays`; operator-triggered `SHOW`/`HIDE`/`UPDATE` commands only; hides cleanly on WS disconnect. |

---

## F. Ordered Phase 1B Implementation Plan

| Task | Objective | Deps | Modules / Paths | Acceptance Criteria | Verification Method |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **T1: Repo & Backend Skeleton** | Initialize FastAPI (`127.0.0.1:8765`), config loader, health endpoint, and SQLite WAL schema. | None | `backend/app/main.py`, `backend/app/db.py`, `backend/app/models.py` | `/health` returns `200`; SQLite opens in `WAL` mode with all core tables. | `pytest` unit/schema test + `curl /health`. |
| **T2: OBS WebSocket v5 Bridge** | Implement async OBS client (Studio Mode, Scene switch, Emergency Slate, Audio Mute/Vol, Refresh). | T1 | `backend/app/obs_client.py`, `backend/app/ws_hub.py` | Connects to local OBS `32.2.2`; Preview/Program & mute state sync in `<200ms`. | Live test against local OBS Studio with WebSocket enabled. |
| **T3: Ranking Center Core & Audit** | Implement manual MENA Hourly & A1 League entry APIs, validation, delta engine, freshness state, and audit log. | T1 | `backend/app/rankings.py`, `backend/app/competitors.py` | Rejects duplicate ranks/competitors; computes deltas; logs corrections; marks `STALE` after 65m/24h. | `pytest` covering validation, deltas, audit log, and stale transitions. |
| **T4: LiveEventProvider & Sim Mode** | Implement `LiveEventProvider` interface, `NullProvider`, `SimulatedEventProvider`, and stubbed `EulerStreamCommunityProvider`. | T1 | `backend/app/live_events/` | Simulation Mode emits tagged `[SIMULATED]` events; adapter swaps cleanly via config. | `pytest` adapter contract tests + WS event stream check. |
| **T5: Match Analysis & AI Analyst** | Implement match state, operator notes persistence, and deterministic Arabic alert/commentary engine. | T3, T4 | `backend/app/matches.py`, `backend/app/analyst.py` | Rank delta triggers Arabic alert; notes persist across restart; optional Ollama fails gracefully if off. | `pytest` rule triggers + SQLite persistence check. |
| **T6: 1920×1080 Broadcast Overlays** | Build 5 TV-Safe RTL HTML/CSS/JS overlays served by FastAPI over `/ws/overlays`. | T2, T3, T5 | `backend/overlays/*` | Transparent 1080p30 rendering in OBS Browser Source; `SHOW`/`HIDE` animations smooth; no `undefined` text. | Visual inspection inside OBS Studio `1920×1080` canvas. |
| **T7: Next.js RTL MCR UI + Electron** | Build Arabic RTL Control Surface (design tokens, Preview/Program tally, 4-Slot Arena, Ranking/Match/Analyst docks) & Electron static wrapper. | T2–T6 | `frontend/`, `electron/` | Fixed `100vh` 1080p layout; zero SaaS clutter; Electron launches FastAPI & UI cleanly with static export. | End-to-end operator walkthrough on Windows 11 host. |
| **T8: System Integration & Soak QA** | Validate full pipeline (UI → FastAPI → OBS → Overlays) and measure RAM/GPU/CPU stability. | T7 | Full stack | Zero crashes over 60-min soak; Emergency Slate cuts in `<500ms`; RAM stays within safe host budget. | Timed soak test + `nvidia-smi` / Windows RAM telemetry log. |

---

## G. Remaining Technical Blockers (Unverified — Do Not Mark Passed)

1. **Real Multi-Stream Video Performance:** 4 simultaneous authorized TikTok LIVE feeds in OBS (CEF vs. Window Capture) have **not** been tested live.
2. **16 GB RAM Host Constraint:** Baseline idle usage (`14.28 / 15.71 GB`) leaves minimal headroom for OBS + 4 streams + TikTok LIVE Studio + Electron.
3. **OBS → TikTok LIVE Studio & Audio Routing:** **VB-Audio Virtual Cable is not installed**, and live A/V sync / echo cancellation inside an authenticated TikTok LIVE Studio session has **not** been verified.
4. **Authorized LIVE Event Validation:** `EulerStreamCommunityProvider` live room event reception (`comment`/`gift`/`like`/`share`) is **not** verified without an owner-authorized stream.

---

## Final Gate

### Recommended Implementation Order
`T1 (Backend/SQLite)` → `T2 (OBS Bridge)` → `T3 (Ranking Center)` → `T4 (LIVE Adapter + Sim)` → `T5 (Match & Analyst)` → `T6 (OBS Overlays)` → `T7 (Next.js RTL + Electron)` → `T8 (Soak QA)`  
*(Run the unattended/attended OBS + VB-Cable + TikTok LIVE Studio hardware check in parallel before `T8`.)*

### Phase 1B Scope Acceptance Checklist
- [ ] Zero paid APIs or subscriptions required for MVP operation.
- [ ] Manual MENA Hourly & A1 League entry with provenance (`MANUAL` / `STALE`) and audit log.
- [ ] Replaceable `LiveEventProvider` with `[SIMULATED]` isolation and gated EulerStream Community adapter.
- [ ] 6 core modules integrated with OBS Studio (`obs-websocket` v5) and 1920×1080 RTL Broadcast Graphics.
- [ ] Static Next.js export inside Electron to protect 16 GB RAM host headroom.

### Decisions Still Required from Project Owner
1. **TikTok Output Path:** Will you install free **VB-Audio Virtual Cable** for OBS Virtual Cam → TikTok LIVE Studio, or does the broadcast account have a **Direct RTMP Stream Key**?
2. **OBS WebSocket Activation:** Approve enabling `obs-websocket` server (`port 4455`) in OBS Studio `32.2.2` before `T2`.
3. **Authorized Test Stream & Community Key:** Will you provide an authorized creator `@handle` + free EulerStream Community key for the `T4` smoke test, or ship `T4` with Simulation Mode only initially?
4. **16 GB RAM Mitigation:** Confirm whether broadcasts will run with background apps closed on this laptop or if a RAM upgrade (32 GB) / second capture PC is planned.

---

**STOPPED AT PHASE 1B PLANNING GATE. Awaiting explicit project-owner approval before starting T1.**
