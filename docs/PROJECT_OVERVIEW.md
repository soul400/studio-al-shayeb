# PROJECT_OVERVIEW.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 0 — Research, Feasibility & Product Design  
**Status:** Documentation Only (No Implementation)  
**Primary Language:** Arabic (RTL)  
**Target Platform:** Local Windows Desktop Application (1920×1080 @ 30 FPS initial target)

---

## 1. Project Identity & Mission

**STUDIO AL-SHAYEB (ستديو الشايب)** is a local-first Windows desktop broadcast production and competition analysis studio purpose-built for **TikTok LIVE** broadcasts in the Arabic/MENA region.

Rather than functioning as a generic analytics dashboard, the system operates as a **television-grade Master Control Room (MCR)** and **live graphics engine**—combining multi-source LIVE monitoring, automated ranking intelligence, match analysis, and OBS-driven broadcast overlays under a single human-operated control surface.

### Visual & Operational Identity
- **Aesthetic:** Hybrid Premium Sports Television + Tier-1 Esports Broadcast.
- **Colorway:** Charcoal Black, Refined Gold, Crisp White, with strict broadcast tally semantics (Red = On-Air/Program, Green = Preview/Ready, Amber = Stale/Warning).
- **Control Philosophy:** Human-in-the-loop broadcast decisions supported by automated data collection, delta detection, and real-time operator alerts.

---

## 2. Approved Product Decisions (Locked Scope)

The following architectural and product decisions are approved and serve as fixed constraints for Phase 0 and Phase 1:

1. **Multi-View Ingestion:** Simultaneous monitoring of multiple LIVE video sources, targeting **4 concurrent video sources** initially.
2. **Automated Ranking Intelligence:**
   - Hourly ranking collection for the **Arabic/MENA** server.
   - Automatic **A1 League** ranking collection.
3. **Production & Distribution Pipeline:**
   - **Control App:** Independent local Windows desktop application (Arabic RTL).
   - **Production Engine:** **OBS Studio** (via `obs-websocket` v5).
   - **Broadcast Destination:** **TikTok LIVE Studio** (or direct RTMP stream key where authorized).
4. **Architecture:** Local-first Windows architecture with persistent local storage (SQLite WAL), zero cloud dependency for core broadcast control, and no fabricated data.

---

## 3. Core Product Modules (6 Approved Modules)

### 3.1 Broadcast Control Center (مركز التحكم بالبث)
- **Scene Management:** One-click switching across pre-configured OBS production scenes (e.g., 4-Up Arena, 1v1 Split, Fullscreen Focus, Leaderboard Break, Starting Soon).
- **Preview & Program (Studio Mode):** Clear separation between `PREVIEW` (next queued scene) and `PROGRAM` (live on-air output) with controlled transition triggers.
- **OBS Integration:** Real-time connection health, scene/source state synchronization, and Virtual Camera status monitoring.
- **Emergency Broadcast Scene (مشهد الطوارئ):** Dedicated hardware-style panic button that immediately cuts `PROGRAM` to a safe fallback slate and mutes live arena audio.

### 3.2 Multi-LIVE Arena (ساحة البثوث المتعددة)
- **4 Simultaneous Sources:** Ingestion and monitoring of up to 4 authorized TikTok LIVE feeds.
- **Individual Audio Controls:** Per-channel mute, dB gain fader, and audio monitoring routing via OBS Audio Mixer.
- **Source Health Monitoring:** Live status indicators (Connected, Buffering/Frozen, Disconnected, Auth/CAPTCHA Blocked).
- **Quick Scene Switching:** Instant promotion of any of the 4 arena feeds to `PROGRAM` fullscreen or `1v1` head-to-head layout.
- **Reconnection Handling:** Manual and automated browser-source refresh / stream recovery workflows without dropping the main broadcast.

### 3.3 Ranking Center (مركز التصنيف والترتيب)
- **Arabic/MENA Hourly Rankings:** Automated collection and display of regional hourly standings.
- **A1 League Rankings:** Tracking of elite A1-tier competitors.
- **Historical Snapshots:** Time-stamped local snapshots stored in SQLite for trend and delta calculation.
- **Ranking Movement Detection:** Automatic detection of rank climbs, drops, new entries, and gap-to-next-rank calculations.
- **Data Freshness Indicators:** Explicit `LIVE`, `STALE`, and `OFFLINE` badges with exact last-sync timestamps; zero fallback to fabricated numbers.

### 3.4 Match Analysis (تحليل المواجهات)
- **Competitor Profiles:** Tracked creator metadata, current tier/league, and historical rank trajectory.
- **Match Tracking:** Structured pre-match, live-match, and post-match state for 1v1 or multi-creator PK/competition tracking.
- **Score & Ranking Comparisons:** Side-by-side comparison of diamond/point velocity, rank delta, and head-to-head context.
- **Operator Analysis Notes:** Persistent local match notes written by the producer/analyst during or before the broadcast.

### 3.5 AI Analyst (المحلل الذكي)
- **Event Alerts:** Rule-driven and optional AI-assisted alerts for major rank surges, A1 League threshold crossings, and close-gap battles.
- **Movement Summaries:** Concise Arabic summaries of hourly leaderboard shifts for the host/commentator.
- **Suggested Commentary:** Short, broadcast-ready talking points tailored to live events.
- **Optional Local AI Integration:** Pluggable local LLM (e.g., Ollama) or deterministic rule engine—never blocking core broadcast operations if disabled.

### 3.6 Broadcast Graphics (الرسوميات التلفزيونية)
Delivered as **1920×1080 transparent HTML/CSS/JS Browser Sources** inside OBS Studio:
- **Lower Thirds (الشريط السفلي):** Competitor name, rank, league badge, and live talking point.
- **Leaderboards (جداول الترتيب):** Full-screen or side-panel Arabic/MENA & A1 League standings.
- **Match Scoreboards (لوحة المواجهة):** 1v1 or 4-way comparative HUD.
- **Breaking News Ticker (شريط الأخبار العاجلة):** Continuous bottom-edge ticker for rank movements and alerts.
- **Countdown Graphics (العد التنازلي):** Pre-show and hourly-reset countdown slates.
- **Scene Transitions:** Custom gold/charcoal stinger or clean wipe transitions aligned with the visual identity.

---

## 4. Target Operational & Performance Baseline

| Parameter | Phase 0 Target | Validation Status |
| :--- | :--- | :--- |
| Operating System | Windows 10 / Windows 11 (64-bit) | Target |
| Simultaneous Video Sources | 4 concurrent LIVE feeds | Requires Phase 1 load testing |
| Broadcast Canvas | 1920×1080 (16:9) | Target (OBS standard) |
| Frame Rate | 30 FPS initial target | Target (reduces CEF/GPU load vs 60 FPS) |
| Audio Management | Independent per-source fader & mute | Supported via OBS `browser_source` / WASAPI |
| Data Integrity | Zero fabricated data; explicit stale indicators | Mandatory architectural rule |
| Persistence | Local-first SQLite (WAL mode) | Target |

---

## 5. Phase 0 Deliverable Index

1. `PROJECT_OVERVIEW.md` — Project identity, approved scope, and module definitions (this document).
2. `FEASIBILITY_REPORT.md` — Technical, operational, and policy feasibility assessment.
3. `TECHNICAL_ARCHITECTURE.md` — Local Windows architecture, data flow, and OBS/overlay integration.
4. `VISUAL_DESIGN_DIRECTION.md` — Broadcast design system, tokens, Arabic RTL rules, and component specs.
5. `INTEGRATION_AND_DATA_SOURCES.md` — Verified API/provider research (TikTools, EulerStream, Official TikTok, OBS, TikTok LIVE Studio).
6. `PHASE_0_FINAL_REPORT.md` — Executive summary, risks, blockers, and Phase 1 approval gate.
