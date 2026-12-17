# STUDIO AL-SHAYEB (ستديو الشايب)

Local-first Windows Desktop Master Control Room (MCR) and 1920×1080 Broadcast Graphics Studio for **TikTok LIVE** competition analysis.

## Architecture
- **Backend (`backend/`):** Python 3.11+ / FastAPI (`127.0.0.1:8765`), SQLite (WAL mode), `obs-websocket` v5 client, Manual-First Ranking Center (`MENA_HOURLY` & `A1_LEAGUE`), Match Analysis, Deterministic AI Analyst (+ optional Ollama), and Replaceable `LiveEventProvider` (`SimulationEventProvider`, `EulerStreamCommunityProvider`, optional `TikToolsProvider` eval).
- **Broadcast Overlays (`backend/overlays/`):** 1920×1080 TV-safe Arabic RTL HTML/CSS/JS Browser Sources served at `http://127.0.0.1:8765/overlays/*.html`.
- **Frontend (`frontend/`):** Next.js 15 + TypeScript (`output: 'export'`, Arabic RTL, Charcoal/Gold/White broadcast design).
- **Desktop Shell (`electron/`):** Electron wrapper launching the local FastAPI engine and static Next.js build.

---

## Local Setup & Launch

### 1. Configure Environment (No Secrets Committed)
Copy `backend/.env.example` to `backend/.env` and fill in your local values:
```powershell
Copy-Item backend\.env.example backend\.env
```
- Set `OBS_WS_PASSWORD` if OBS WebSocket authentication is enabled.
- Optionally set `EULERSTREAM_API_KEY` for authorized LIVE event testing.

### 2. Install & Build
```powershell
# Backend dependencies (already satisfied if using local Python 3.11 env)
python -m pip install -r backend\requirements.txt

# Frontend build (static export for 16 GB RAM efficiency)
cd frontend
npm install
npm run build
cd ..

# Electron shell (optional desktop launch)
cd electron
npm install
cd ..
```

### 3. Run Application
- **Option A — Electron Desktop App:**
  ```powershell
  cd electron; npm start
  ```
- **Option B — Backend + Browser (Development / Lightweight):**
  ```powershell
  cd backend
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
  ```
  Serve `frontend/out` locally or run `cd frontend; npm run dev` and open `http://127.0.0.1:3000`.

### 4. OBS Studio & TikTok LIVE Studio Setup
1. In **OBS Studio (28+)**, open `Tools -> WebSocket Server Settings`, enable **WebSocket Server** on port `4455`, and match `OBS_WS_PASSWORD` in `backend/.env`.
2. Add Browser Sources (`1920×1080`, `30 FPS`, enable *"Shutdown source when not visible"* where appropriate):
   - `http://127.0.0.1:8765/overlays/lower-third.html`
   - `http://127.0.0.1:8765/overlays/leaderboard.html`
   - `http://127.0.0.1:8765/overlays/scoreboard.html`
   - `http://127.0.0.1:8765/overlays/ticker.html`
   - `http://127.0.0.1:8765/overlays/countdown.html`
   - `http://127.0.0.1:8765/overlays/live-status.html`
3. **Audio Routing to TikTok LIVE Studio:**
   - OBS Virtual Camera outputs **video only**.
   - Install free **VB-Audio Virtual Cable**, set OBS Monitoring Device to `CABLE Input`, capture `CABLE Output` in TikTok LIVE Studio, and **mute** TikTok LIVE Studio's Desktop Audio to prevent echo. *(Or use a Direct RTMP Stream Key in OBS if your TikTok account is eligible.)*
