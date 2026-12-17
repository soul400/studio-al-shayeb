# INTEGRATION_AND_DATA_SOURCES.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 0 — Verified Integration & Data Provider Research  
**Policy:** Strict separation of **Verified Documentation Facts** vs. **Unverified Claims Requiring Live Testing**.

---

## 1. OBS Studio Integration (`obs-websocket` v5)

- **Status:** **VERIFIED** (Built natively into OBS Studio 28+).
- **Protocol:** JSON over WebSocket (`ws://127.0.0.1:4455`), OpCode 6 (Request), OpCode 7 (Response), OpCode 5 (Event).
- **Required Capabilities & Verified Requests:**
  - **Studio Mode:** `GetStudioModeEnabled`, `SetStudioModeEnabled`, `GetPreviewScene`, `SetPreviewScene`, `TriggerStudioModeTransition`.
  - **Scene/Source Control:** `GetSceneList`, `SetCurrentProgramScene`, `GetSceneItemList`, `SetSceneItemEnabled`, `SetSceneItemTransform`, `SetInputSettings`.
  - **Browser Source Refresh:** `PressInputPropertiesButton` (`refresh`).
  - **Audio Mixer:** `SetInputMute`, `SetInputVolume` (`inputVolumeDb` / `inputVolumeMul`), `SetInputAudioMonitorType`.
  - **Virtual Camera:** `GetVirtualCamStatus`, `StartVirtualCam`, `StopVirtualCam`.
- **Practical Notes:**
  - Use `fps: 30` and `"Shutdown source when not visible"` on heavy Browser Sources to control GPU/CEF load.
  - Use `"Control audio via OBS"` on Browser Sources for independent mixer faders.

---

## 2. TikTok LIVE Studio Integration

- **Status:** **VERIFIED LIMITATIONS** (No local control API).
- **Video Output from OBS:**
  - **Primary:** **OBS Virtual Camera** (recognized by TikTok LIVE Studio as a webcam/video capture device).
  - **Fallback 1:** OBS Window/Fullscreen Projector + TikTok LIVE Studio Window Capture.
  - **Fallback 2 (Best Quality if Eligible):** **Direct RTMP Stream Key** from TikTok (typically requires 1,000+ followers / eligible account), bypassing TikTok LIVE Studio completely.
- **Audio Output from OBS:**
  - **Verified Limitation:** **OBS Virtual Camera carries video only—zero audio.**
  - **Required Bridge:** **VB-Audio Virtual Cable** (or VoiceMeeter). Route OBS Monitoring Output (`Monitor and Output`) to `CABLE Input`, capture `CABLE Output` in TikTok LIVE Studio, and **mute** TikTok LIVE Studio's desktop audio to prevent echo/double-audio.
- **Untested:** End-to-end A/V sync drift over multi-hour broadcasts between OBS Virtual Cam + VB-Cable and TikTok LIVE Studio must be tested on the target Windows hardware in Phase 1.

---

## 3. TikTok LIVE Video Sources (4 Simultaneous Feeds)

- **Authorized Ingestion Methods:**
  1. **OBS Browser Source (`tiktok.com/@username/live`):** Cleanest programmatic control via `obs-websocket` + `"Control audio via OBS"`. **Known Limitation:** TikTok's anti-bot protection frequently triggers CAPTCHAs, login prompts, or blank video inside OBS's embedded Chromium (CEF) because it lacks normal browser cookies/fingerprints.
  2. **External Browser Profiles + OBS Window Capture + Application Audio Capture (`wasapi_process_output_capture`):** More resilient against CAPTCHAs (operator logs in once in standard Chrome/Edge), but requires managing 4 browser windows and per-process audio capture.
  3. **Direct Stream URL Extraction (`TikTokLive` / EulerStream):** Lowest CPU/GPU load, **but** relies on reverse-engineered signatures and ephemeral stream URLs that can break when TikTok updates protocols.
- **Platform Policy & Copyright:**
  - TikTok's LIVE Community Guidelines & IP Policy **prohibit unauthorized restreaming or screen-capturing of other creators' LIVE broadcasts**.
  - **Operational Rule:** Only **authorized/consenting creators** may be ingested into Multi-LIVE Arena. No CAPTCHA/bot-bypass automation will be built.

---

## 4. Ranking Data Providers (Arabic/MENA Hourly & A1 League)

### 4.1 Official TikTok APIs (Display API & Research API)
- **Status:** **VERIFIED — NOT SUPPORTED.**
- Neither TikTok's Display API nor Research API exposes public LIVE creator leaderboards, diamond earnings, hourly regional rankings, or A1 League standings.

### 4.2 TikTools (`tik.tools`)
- **Documentation:** `tik.tools` / `tiktools.mintlify.app` / NPM `tiktok-live-api-ranks` / `@tiktool/live`.
- **What Is Documented:**
  - **Regional Leaderboards:** Supports regional boards including **`MENA`** (grouping `AE`, `SA`, `EG`, `KW`, `QA`, etc.). Top 10 on sandbox; unmasked Top 99 on **Pro** and above.
  - **League Rankings:** Tracks 18-tier TikTok LIVE leagues (**`A1`** down to `D5`). Unmasked League Rankings require **Ultra** tier (or Agency PASS).
  - **Endpoints:** `api.tik.tools` and `direct.tik.tools` (bypassing edge networks for stability); authentication via `x-api-key` header.
- **Documented Pricing Tiers (Subject to Provider Changes):**
  - **Sandbox:** 7-day evaluation key (no credit card).
  - **Basic:** \$19/mo (or ~\$7/wk) — 10K req/day, 20 WS connections.
  - **Pro:** \$49/mo (or ~\$15/wk) — 75K req/day, 50 WS connections, **unmasked Leaderboard API**.
  - **Ultra:** \$149/mo (or ~\$45/wk) — 300K req/day, 250 WS connections, **unmasked League Rankings** + Gift Catalog.
  - **Agency Plans:** \$99/mo (Starter) to \$399/mo (Global).
- **Unverified / Must Be Tested Live Before Phase 1 Build:**
  - Whether the API exposes **true hourly rolling/fixed MENA rankings** vs. daily-only leaderboards.
  - Exact historical snapshot retention and rate-limit behavior under hourly polling.

### 4.3 EulerStream (`eulerstream.com`)
- **Documentation:** Managed backend powering `TikTokLive` (Python) and `TikTok-Live-Connector` (Node.js).
- **What Is Documented:**
  - **Pricing:** Free tier; Business base ~\$50/mo + modular add-ons (\$50/mo Premium Webcast Routes for live room rankings; \$50/mo TikTok Dataset Catalog Routes for 80+ country leaderboards & daily rank history; \$50/mo Priority FIFO queue; \$25/mo Enterprise server).
- **Gaps:**
  - Public documentation emphasizes **daily country leaderboards** and **room-level events**, not explicitly **MENA hourly** or **A1 League** endpoints. Suitable as a backup for room-level event tracking (gifts/battles) if needed, but **not verified** as a primary replacement for A1 League rankings.

---

## 5. Data Reliability & Integrity Policy

1. **No Fabricated Data:** If an API returns an error, rate-limit (`429`), or schema mismatch, the system **must never** generate placeholder or estimated ranks.
2. **Freshness State Machine:**
   - `LIVE`: Valid snapshot received within the expected cycle (< 65 minutes for hourly boards).
   - `STALE`: Missed 1+ expected cycles; last valid SQLite snapshot remains visible with an amber warning badge and exact age.
   - `OFFLINE`: Provider unreachable or API key invalid; broadcast graphics hide stale rank tickers unless manually overridden by the operator.
