# PHASE_0_FINAL_REPORT.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Project:** STUDIO AL-SHAYEB (ستديو الشايب)  
**Phase:** 0 — Research, Feasibility & Product Design Gate  
**Date:** 2026-12-08  

---

## 1. Executive Summary

Phase 0 research, technical validation, architecture specification, and broadcast visual design direction for **STUDIO AL-SHAYEB (ستديو الشايب)** are complete.

The system is designed as a **local-first Windows Master Control Room (MCR)** and **1920×1080 television-grade graphics engine** for TikTok LIVE competition analysis and broadcasting. The core architecture—**Electron + Next.js (Arabic RTL) + Python (FastAPI) + SQLite (WAL) + OBS Studio (`obs-websocket` v5)**—is technically sound, lightweight, and avoids unnecessary cloud infrastructure.

However, live external testing is still required on **two critical dependencies** before full-scale Phase 1 implementation: (1) verifying exact **hourly MENA** and **A1 League** payload granularity on a live TikTools API key, and (2) benchmarking **4 simultaneous TikTok LIVE video feeds + OBS Virtual Camera + VB-Audio Cable → TikTok LIVE Studio** on the target Windows workstation.

---

## 2. Research Findings

1. **OBS Studio (`obs-websocket` v5):** Native in OBS 28+. Fully supports Studio Mode (`Preview`/`Program` tally), scene/item switching, Browser Source refresh, per-source audio mixer control (`SetInputMute`, `SetInputVolume`, `SetInputAudioMonitorType`), and Virtual Camera control.
2. **TikTok LIVE Studio:** Closed desktop client with **no local control API**. **OBS Virtual Camera carries video only (no audio)**, requiring **VB-Audio Virtual Cable** (or VoiceMeeter) with strict echo-prevention routing—unless the account is eligible for a **Direct RTMP Stream Key** (which bypasses TikTok LIVE Studio).
3. **Multi-LIVE Video Sources (4 Concurrent):** Loading `tiktok.com/@user/live` inside OBS Browser Sources (`browser_source`) enables per-source audio faders, **but** TikTok's anti-bot protection frequently triggers CAPTCHAs/login walls in embedded Chromium. External browser profiles + OBS Window/Application Audio Capture is a necessary fallback.
4. **Ranking Data:**
   - **Official TikTok APIs (Display & Research)** do **not** provide LIVE leaderboards or A1 League standings.
   - **TikTools (`tik.tools`)** is the primary candidate: documents `MENA` regional boards (Pro tier ~\$49/mo for unmasked Top 99) and 18-tier `A1`–`D5` League rankings (Ultra tier ~\$149/mo).
   - **EulerStream (`eulerstream.com`)** documents 80+ country daily leaderboards and room-level events (Business \$50/mo + \$50/mo add-ons), suitable as a secondary room-event source.

---

## 3. Recommended Architecture

- **Control UI:** Electron + Next.js (TypeScript, static/local bundle, `dir="rtl"`).
- **Local Orchestrator:** Python 3.11+ / FastAPI (`127.0.0.1:8765`) managing `obs-websocket` v5, `APScheduler` hourly ranking jobs, delta detection, and optional local AI (e.g., Ollama).
- **Persistence:** SQLite in WAL mode (`studio_alshayeb.db`) for ranking snapshots, competitors, matches, operator notes, and alert logs.
- **Broadcast Graphics:** Lightweight 1920×1080 transparent HTML/CSS/JS overlays served by FastAPI directly to OBS Browser Sources over local WebSocket (`/ws/overlays`), offloading all graphics rendering to OBS.

---

## 4. Visual Direction

- **Identity:** Hybrid Premium Sports Television (beIN SPORTS / UCL) + Tier-1 Esports HUD (BLAST Premier / ESL).
- **Palette:** Charcoal Black (`#0B0D10`, `#13161B`, `#1B1F26`), Refined Gold (`#C9A24D`, `#E2C275`), Crisp White (`#F5F6F8`), with strict tally semantics (`#D92D20` On-Air Red, `#12B76A` Preview Green, `#F79009` Stale Amber).
- **Typography:** `IBM Plex Sans Arabic` / `Cairo` for RTL UI and broadcast lower-thirds; `IBM Plex Mono` (`tabular-nums`) for clocks, ranks, deltas, and dB meters.
- **Discipline:** Fixed `100vh` 1920×1080 MCR grid, `1px` structural hairlines, zero SaaS cards/neon glows, and 90%/93% TV Safe Areas on all OBS overlays.

---

## 5. Verified Data Sources & Actual Integration Limitations

| Integration | Verified Capability | Actual Limitation |
| :--- | :--- | :--- |
| **OBS WebSocket v5** | Full Studio Mode, Scenes, Audio Mixer, Virtual Cam | Requires OBS 28+ running locally with WebSocket server enabled |
| **TikTok LIVE Studio** | Accepts OBS Virtual Cam + VB-Cable audio | No local API; Virtual Cam has no audio; manual "Go Live" |
| **TikTools API** | Regional (`MENA`) & League (`A1`–`D5`) endpoints documented | Unmasked League requires Ultra (~\$149/mo); **hourly MENA granularity unverified live** |
| **EulerStream API** | Live room events, 80+ country daily leaderboards | **A1 League & MENA hourly parity not confirmed** in public docs |
| **Official TikTok APIs** | User profile / academic video research | **Zero LIVE leaderboard or diamond data** |

---

## 6. Known Risks

1. **Platform Policy / Copyright:** TikTok prohibits unauthorized restreaming of other creators' LIVE broadcasts. *Mitigation:* Enforce authorized/consenting creator sources only + instant Emergency Slate.
2. **Anti-Bot / CAPTCHA on 4 LIVE Sources:** Embedded Chromium may hit login/CAPTCHA walls. *Mitigation:* Support external browser Window Capture + Application Audio Capture fallback; no automated CAPTCHA bypasses.
3. **API Granularity & Uptime Risk:** Third-party TikTok scrapers can change schemas or experience rate limits. *Mitigation:* Strict `LIVE` / `STALE` / `OFFLINE` indicators; zero fabricated data.
4. **Windows GPU/CPU Load:** 4 video decoders + OBS + Electron + TikTok LIVE Studio on one machine. *Mitigation:* 30 FPS target, NVENC/AMF hardware encoding, "Shutdown source when not visible".

---

## 7. Final Recommendations

1. **Approve a 48-hour Technical Spike (Phase 1A)** before full UI/feature build:
   - Test a live TikTools Sandbox/Pro/Ultra key against `MENA` hourly and `A1` League endpoints.
   - Benchmark 4 simultaneous LIVE feeds + OBS Virtual Cam + VB-Cable → TikTok LIVE Studio on the actual broadcast PC.
2. **Confirm Direct Stream Key Eligibility:** If the broadcast TikTok account can obtain a Stream Key, use direct RTMP from OBS to eliminate Virtual Camera + VB-Cable audio complexity.
3. **Lock Visual Tokens Early:** Build the 1920×1080 OBS Browser Source overlays and Arabic RTL MCR shell strictly from `VISUAL_DESIGN_DIRECTION.md`.

---

## 8. Phase 1 Proposed Scope (Pending Approval)

1. **Phase 1A — Validation Spike:** Live TikTools API schema verification + 4-source OBS/TikTok LIVE Studio hardware benchmark.
2. **Phase 1B — Core Engine & Persistence:** FastAPI backend, SQLite WAL schema, `obs-websocket` v5 client, hourly ranking collector + freshness state machine.
3. **Phase 1C — MCR Control UI & Overlays:** Electron + Next.js Arabic RTL Control Surface (Broadcast Control, Multi-LIVE Arena, Ranking Center, Match Analysis) + 5 OBS Browser Source graphics.
4. **Phase 1D — AI Analyst & QA:** Deterministic event alert engine, optional local LLM commentary, and 2-hour continuous broadcast soak test.

---

## 9. Explicit Unresolved Questions (For Project Owner)

1. **API Budget & Tier:** Is the project owner approved to subscribe to **TikTools Ultra (~\$149/mo)** (required for unmasked A1 League data) or **Pro (~\$49/mo)**, and can a Sandbox key be provided for Phase 1A verification?
2. **TikTok Output Method:** Does the target TikTok broadcast account have a **Direct RTMP Stream Key**, or must we build around **OBS Virtual Camera + VB-Audio Cable → TikTok LIVE Studio**?
3. **Source Authorization Model:** Will the 4 Multi-LIVE sources be consenting tournament participants/partners, and what fallback slate should appear if a creator's stream hits a TikTok CAPTCHA or goes offline?
4. **Target Broadcast Hardware:** What are the CPU, GPU (NVIDIA/AMD), and RAM specs of the Windows PC that will run OBS + 4 LIVE sources + TikTok LIVE Studio?

---

PHASE_0_COMPLETE_WITH_BLOCKERS
