# 01 — Product Vision and Requirements

## 1. Original Concept & Business Objectives

STUDIO AL-SHAYEB (ستديو الشايب) was conceived as a television-grade live broadcast studio and analytical command center for Arabic/MENA TikTok LIVE competitions. Its primary business objectives are:
1. Deliver broadcast-ready visual authority (Sports TV + Esports HUD aesthetic) at 1920×1080.
2. Operate 100% locally on a Windows workstation without mandatory cloud subscriptions.
3. Keep human operators in final command of on-air decisions while automating delta calculations, freshness tracking, and Arabic commentary generation.

## 2. Approved Product Decisions (Phase 0 → Phase 1B)

- **Free-First Strategy:** Zero mandatory paid APIs or cloud services. Following Phase 1A/1B.1 findings that TikTools (`403` without key; Ultra ~\$149/mo for unmasked A1) and EulerStream (`401` Business plan for `/webcast/rankings`) paywall leaderboard endpoints, **MENA_HOURLY** and **A1_LEAGUE** rankings are **manually entered and audited**.
- **Replaceable Provider Architecture:** `LiveEventProvider` (`SimulationEventProvider`, `EulerStreamCommunityProvider`, `TikToolsProvider`) and `VideoSourceProvider` (`BrowserSourceProvider`, `WindowCaptureProvider`, `FallbackSlateProvider`, `SimulatedVideoProvider`) allow future provider swaps without core redesign.
- **Arabic RTL First:** Full `dir="rtl"` interface with explicit `dir="ltr"` isolation for clocks, dB meters, `@handles`, and tabular scores.
- **Four-Source Multi-LIVE Target:** 4 independent Arena slots with lazy activation (`is_active`) to respect 16 GB RAM / 4 GB VRAM hardware constraints.

## 3. Functional Requirements vs. Implementation Status

| Requirement | Implementation Status | Source Reference |
| :--- | :--- | :--- |
| Broadcast Control (Preview/Program, Scenes, Emergency, Overlays) | **Implemented** | `backend/app/obs_client.py`, `frontend/src/components/BroadcastControlPanel.tsx` |
| Multi-LIVE Arena (4 slots, Add/Edit/Clear/Reorder, Lazy Start/Stop, Audio) | **Implemented** | `backend/app/services/arena.py`, `frontend/src/components/MultiLiveArenaPanel.tsx` |
| Ranking Center (MENA_HOURLY, A1_LEAGUE, Bulk Parse, Deltas, Audit, Freshness) | **Implemented** | `backend/app/services/rankings.py`, `frontend/src/components/RankingCenterTab.tsx` |
| Match Analysis (1V1/4WAY, Scoreboard, Notes, Timeline) | **Implemented** | `backend/app/services/matches.py`, `frontend/src/components/MatchAnalysisTab.tsx` |
| AI Analyst (Deterministic Arabic Alerts, Evidence Refs, Optional Ollama) | **Implemented** | `backend/app/services/matches.py`, `frontend/src/components/AiAnalystTab.tsx` |
| Broadcast Graphics (9 × 1920×1080 TV-Safe RTL Overlays) | **Implemented** | `backend/overlays/*.html` |
| Windows Desktop Installer (Standalone Python + Electron NSIS) | **Implemented & Verified** | `electron/main.js`, `electron/package.json`, `dist-win/` |
