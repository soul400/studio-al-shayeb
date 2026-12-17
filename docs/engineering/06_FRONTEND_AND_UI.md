# 06 — Frontend and User Interface Reference

## 1. Next.js Static Architecture

- **Configuration (`frontend/next.config.mjs`):** `output: 'export'` with `images: { unoptimized: true }`, producing a self-contained static bundle in `frontend/out/` loaded directly by Electron (`BrowserWindow.loadFile`) without a running Node.js server.
- **Root Layout (`frontend/src/app/layout.tsx`):** `<html lang="ar" dir="rtl">`.
- **Dynamic API Resolution (`frontend/src/lib/api.ts`):** Reads `?apiPort=<port>` from `window.location.search` (passed by Electron when resolving port conflicts) and falls back to `NEXT_PUBLIC_API_BASE` or `http://127.0.0.1:8765`.

## 2. Visual Identity & Design Tokens (`frontend/src/app/globals.css`)

- **Surface Tokens:** `--bg-canvas: #0B0D10`, `--bg-surface: #13161B`, `--bg-elevated: #1B1F26`, `--border-hairline: #262B35`.
- **Brand & Text Tokens:** `--gold-primary: #C9A24D`, `--gold-highlight: #E2C275`, `--gold-muted: #8F702E`, `--text-primary: #F5F6F8`, `--text-secondary: #9CA3AF`.
- **Broadcast Tally Semantics:** `--tally-program: #D92D20` (On-Air Red), `--tally-preview: #12B76A` (Preview Green), `--status-stale: #F79009` (Stale/Warning Amber).
- **Typography:** `IBM Plex Sans Arabic` (`Cairo` fallback) for Arabic UI; `IBM Plex Mono` with `font-variant-numeric: tabular-nums` and `.mono-ltr` (`direction: ltr; unicode-bidi: isolate`) for clocks, dB meters, ranks, and `@handles`.

## 3. Master Control Room (MCR) Layout (`frontend/src/app/page.tsx`)

Fixed `100vh` (`mcr-shell`) grid:
1. **Top Telemetry Bar (`TopTelemetryBar.tsx`, `48px`):** Studio title, OBS connection badge, Ranking freshness badge, LIVE event provider badge, Host RAM/VRAM pressure pill, live clock, and **Emergency Slate (`مشهد الطوارئ`)** button.
2. **Right Column (`44%` width in RTL):** `BroadcastControlPanel.tsx` (Preview/Program monitors, OBS WS connect bar, Scene Deck, 9-overlay control deck) + TikTok LIVE Studio audio routing note.
3. **Left Column (`56%` width in RTL):**
   - Top (`46%`): `MultiLiveArenaPanel.tsx` (2×2 grid of 4 independent Arena slots).
   - Bottom (`54%`): Tabbed Intelligence Dock switching between `RankingCenterTab.tsx`, `MatchAnalysisTab.tsx`, and `AiAnalystTab.tsx`.

## 4. Visual QA Artifacts

During Phase 1B Visual QA, 1920×1080 headless Chromium screenshots were captured and inspected in the session scratch directory (`mcr_desktop_1080p.png`, `mcr_final_1080p.png`, `overlay_leaderboard_1080p.png`, `overlay_lower_third_1080p.png`, `overlay_scoreboard_1080p.png`, `overlay_match_intro_1080p.png`). No screenshots are committed inside the repository tree.
