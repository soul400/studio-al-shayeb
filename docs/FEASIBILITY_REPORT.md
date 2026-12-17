# FEASIBILITY_REPORT.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 0 — Research & Feasibility Validation  
**Purpose:** Evaluate technical, operational, legal/platform-policy, and performance feasibility before Phase 1 implementation.

---

## 1. Executive Feasibility Summary

| Domain | Feasibility Verdict | Confidence | Key Constraint / Risk |
| :--- | :--- | :--- | :--- |
| **OBS Studio Control (`obs-websocket` v5)** | **FEASIBLE** | High (Verified Docs) | Requires OBS 28+ with WebSocket v5 enabled; Studio Mode + Audio Mixer fully supported. |
| **OBS → TikTok LIVE Studio Output** | **FEASIBLE WITH WORKAROUND** | Medium-High (Needs local test) | OBS Virtual Camera carries **video only**. Audio requires VB-Audio Cable / VoiceMeeter + echo-prevention discipline. |
| **4 Simultaneous TikTok LIVE Sources** | **CONDITIONALLY FEASIBLE** | Medium (High operational risk) | Embedded OBS Browser Sources (`tiktok.com/@user/live`) frequently trigger CAPTCHA/login walls; 4× Chromium video decoders tax CPU/GPU; **platform ToS restricts unauthorized restreaming**. |
| **Arabic/MENA Hourly & A1 League Data** | **CONDITIONALLY FEASIBLE** | Medium (Needs API key test) | Official TikTok APIs do **not** expose LIVE leaderboards. Third-party APIs (TikTools / EulerStream) exist at paid tiers, but **hourly MENA vs. daily granularity** and **A1 League endpoint stability** require live API validation. |
| **Local Windows Stack (Electron/Next.js/FastAPI/SQLite)** | **FEASIBLE** | High | Lightweight and cloud-free; must avoid Electron + OBS rendering duplication by serving overlays directly to OBS Browser Sources. |

---

## 2. Detailed Domain Analysis

### 2.1 OBS Studio Production Engine
- **Verified Capabilities (`obs-websocket` v5, native in OBS 28+):**
  - **Studio Mode (Preview/Program):** `GetStudioModeEnabled`, `SetStudioModeEnabled`, `GetPreviewScene`, `SetPreviewScene`, `TriggerStudioModeTransition`.
  - **Scenes & Sources:** `GetSceneList`, `SetCurrentProgramScene`, `GetSceneItemList`, `SetSceneItemEnabled`, `SetSceneItemTransform`, `SetInputSettings`.
  - **Browser Source Refresh:** `PressInputPropertiesButton` (`refresh`) to recover stalled graphics or web feeds.
  - **Per-Source Audio Control:** `SetInputMute`, `SetInputVolume` (dB or multiplier), `SetInputAudioMonitorType`.
  - **Virtual Camera:** `StartVirtualCam`, `StopVirtualCam`, `GetVirtualCamStatus`.
- **Performance Assessment:**
  - Running 1920×1080 @ 30 FPS with hardware encoding (NVIDIA NVENC / AMD AMF) is standard for OBS.
  - Enabling **"Shutdown source when not visible"** and capping **Browser Source FPS to 30** significantly reduces GPU/CEF memory overhead.
  - **Unverified Target:** Simultaneous decoding of 4 live video streams + 4+ transparent broadcast graphic overlays on the target production PC has not yet been benchmarked.

### 2.2 TikTok LIVE Studio Compatibility
- **Verified Limitation:** **OBS Virtual Camera transmits video only—no audio.** TikTok LIVE Studio treats it strictly as a webcam device.
- **Audio Routing Requirement:**
  - Must use a virtual audio bridge (**VB-Audio Virtual Cable** or **VoiceMeeter**).
  - In OBS Advanced Audio Properties, broadcast sources are set to `Monitor and Output` routed to `CABLE Input` (Windows Audio Monitoring Device).
  - In TikTok LIVE Studio, `CABLE Output` is added as an audio input source, and TikTok LIVE Studio's default Desktop Audio capture **must be muted** to prevent double-audio / echo loops.
- **Alternative Output Paths:**
  1. **Direct RTMP Stream Key (Recommended if eligible):** If the broadcasting TikTok account has a Stream Key (typically requires 1,000+ followers / account eligibility), OBS streams directly to TikTok—eliminating Virtual Camera and Virtual Audio Cable entirely.
  2. **OBS Fullscreen/Window Projector + Window Capture:** Fallback if Virtual Camera fails to appear in TikTok LIVE Studio, though still requires separate audio routing.
  3. **DistroAV / NDI Virtual Webcam:** Possible, but adds unnecessary network/driver complexity on a single-PC setup compared to Virtual Camera + VB-Cable.
- **Limitation:** TikTok LIVE Studio has **no public local API or WebSocket**. STUDIO AL-SHAYEB can automate OBS completely, but starting/stopping the final "Go Live" button inside TikTok LIVE Studio remains a manual operator action.

### 2.3 Multi-LIVE Video Sources (4 Simultaneous TikTok LIVEs)
- **Technical Bottlenecks:**
  1. **Anti-Bot / CAPTCHA / Login Walls:** TikTok's web player (`tiktok.com/@username/live`) inside OBS's embedded Chromium (CEF) often triggers CAPTCHAs, login prompts, or blank frames because CEF lacks standard Chrome/Edge session cookies and browser fingerprints.
  2. **Resource Multiplier:** 4 simultaneous Chromium Browser Sources decoding live H.264/HEVC video consume substantial RAM, VRAM, and CPU.
  3. **Audio Isolation:** OBS Browser Source supports `"Control audio via OBS"`, giving each source an independent mixer fader. If captured via external Chrome/Edge windows instead, audio isolation requires OBS **Application Audio Capture (BETA / WASAPI)** per browser profile process.
- **Ingestion Options Ranked by Reliability:**
  - **Option A (Web Player in Isolated Browser Profiles + OBS Window/Audio Capture):** More resilient against CAPTCHAs than OBS CEF because operators can log in once in a real browser profile, though slightly clunkier window management.
  - **Option B (OBS Browser Source + `"Control audio via OBS"`):** Cleanest UI/automation via `obs-websocket`, but vulnerable to TikTok CEF bot-detection and requires manual OBS "Interact" if a CAPTCHA appears.
  - **Option C (Direct Stream Extraction via `TikTokLive` / EulerStream FLV/HLS URL into OBS Media Source / FFmpeg):** Lowest CPU/GPU overhead (no Chromium), **but** URLs are ephemeral/signed, tied to unofficial reverse-engineered protocols, and prone to sudden breakage when TikTok updates signatures.
- **Platform Policy & Legal Risk (CRITICAL):**
  - TikTok's LIVE Community Guidelines and Intellectual Property Policy **prohibit restreaming or screen-capturing other creators' LIVE broadcasts without explicit permission**.
  - **Mitigation:** STUDIO AL-SHAYEB must be operated strictly with **authorized sources** (e.g., tournament participants who consented, partner creators, or official co-broadcast agreements). The software itself will not include automated anti-bot/CAPTCHA bypasses.

### 2.4 Ranking Data (Arabic/MENA Hourly & A1 League)
- **Official TikTok APIs (Display API & Research API):**
  - **Verified Fact:** Neither API provides TikTok LIVE leaderboards, diamond earnings, hourly rankings, or A1 League standings.
- **Third-Party Providers:**
  - **TikTools (`tik.tools`):**
    - Documents regional leaderboards (including `MENA` grouping `AE`, `SA`, `EG`, `KW`, `QA`, etc.) and 18-tier League rankings (`A1`–`D5`).
    - **Cost:** Sandbox (7-day trial); Basic (\$19/mo); **Pro** (\$49/mo — unmasked Top 99 Leaderboard); **Ultra** (\$149/mo — unmasked **League Rankings** + 300K req/day).
    - **Unverified Risk:** Primary documentation confirms daily/regional leaderboards and league tiers, but **exact hourly rolling/fixed MENA leaderboard availability and historical depth must be verified with a live Sandbox/Pro/Ultra test call** before Phase 1 build.
  - **EulerStream (`eulerstream.com`):**
    - Documents 80+ country leaderboards, daily rank history, and live room rankings under Business (\$50/mo) + Catalog/Webcast add-ons (\$50/mo each).
    - **Unverified Risk:** Strong for room events and daily country boards, but **A1 League and MENA hourly parity are not confirmed in public docs**.
- **Reliability & Data Integrity:**
  - Third-party TikTok data providers rely on reverse-engineered mobile/web protocols. Outages, schema changes, and rate limits can occur.
  - Therefore, STUDIO AL-SHAYEB **must never fabricate data** on API failure; it must retain the last valid SQLite snapshot, mark it `STALE` with an age timer, and alert the operator.

### 2.5 Local Windows Architecture
- **Stack:** `Electron + Next.js (TypeScript) + Python (FastAPI) + SQLite (WAL) + WebSocket + obs-websocket v5`.
- **Feasibility:** High.
  - **FastAPI** handles background hourly polling, delta detection, SQLite WAL writes, optional local AI, and persistent `obs-websocket` v5 connection.
  - **Electron + Next.js** renders the Arabic RTL Master Control interface.
  - **OBS Browser Sources** load lightweight HTML/CSS/JS overlay routes served directly by FastAPI/Next.js on `http://127.0.0.1:<port>/overlays/...`—meaning OBS renders broadcast graphics natively at 1920×1080 without Electron duplicating video frames.

---

## 3. Top Feasibility Risks & Recommended Mitigations

1. **TikTok ToS / Copyright Enforcement on Multi-LIVE:** Restrict operations to consenting/authorized creators; include an on-screen attribution/source badge and instant Emergency Slate cut.
2. **TikTok Anti-Bot / CAPTCHA on Embedded Sources:** Support both OBS Browser Source and external Window/Application Audio Capture fallback; never implement CAPTCHA bypasses.
3. **Unverified Hourly MENA / A1 League Endpoint Granularity:** Gate Phase 1 Ranking Center implementation on a 48-hour live API evaluation using a TikTools evaluation/Pro/Ultra key.
4. **Audio Echo / Desync in TikTok LIVE Studio:** Standardize a documented VB-Audio Cable routing profile (or direct RTMP Stream Key if eligible) and include an in-app pre-flight audio checklist.
5. **GPU/CPU Saturation (4 Streams + OBS + Electron):** Enforce 30 FPS canvas & browser source cap, NVENC/AMF hardware encoding, and "Shutdown source when not visible" on inactive scenes.
