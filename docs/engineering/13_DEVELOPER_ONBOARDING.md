# 13 — Developer Onboarding and Operations

## 1. Prerequisites
- Windows 10/11 (64-bit), Python `3.11+`, Node.js `20+` (built on `v26.13.0`), OBS Studio `28+` (`32.2.2` verified installed).

## 2. Local Development Setup
```powershell
# Backend
Copy-Item backend\.env.example backend\.env
python -m pip install -r backend\requirements.txt

# Frontend
cd frontend; npm install; cd ..

# Electron
cd electron; npm install; cd ..
```

## 3. Running & Testing Locally
```powershell
# Run Backend Tests
$env:PYTHONPATH = "backend"; python -m pytest backend/tests/test_core.py -v

# Start Backend Dev Server
cd backend; python -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload

# Start Frontend Dev Server (in second terminal)
cd frontend; npm run dev

# Or Launch Full Electron Desktop Shell (after `npm run build` in frontend/)
cd electron; npm start
```

## 4. Where to Start When Modifying Modules
- **OBS / Broadcast Control:** `backend/app/obs_client.py` & `frontend/src/components/BroadcastControlPanel.tsx`
- **Multi-LIVE Arena:** `backend/app/services/arena.py` & `frontend/src/components/MultiLiveArenaPanel.tsx`
- **Ranking Center:** `backend/app/services/rankings.py` & `frontend/src/components/RankingCenterTab.tsx`
- **Match Analysis & AI Analyst:** `backend/app/services/matches.py`, `MatchAnalysisTab.tsx`, `AiAnalystTab.tsx`
- **Overlays:** `backend/overlays/*.html` & `backend/overlays/overlay-client.js`

## 5. Common Troubleshooting
- **Windows Proxy Blocking `127.0.0.1`:** When testing local endpoints from Python `urllib`, bypass system proxy with `urllib.request.ProxyHandler({})` (as used in QA scripts).
- **OBS Connection Refused:** Enable WebSocket server on `port 4455` in OBS `Tools -> WebSocket Server Settings`.
- **Database Inspection:** Open `%APPDATA%\studio-al-shayeb\data\studio_alshayeb.db` (packaged) or `backend\data\studio_alshayeb.db` (dev) using `sqlite3`.
