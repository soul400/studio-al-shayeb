# 02 — System Architecture

## 1. Architecture Overview

STUDIO AL-SHAYEB uses a three-tier local Windows architecture:
1. **Desktop Shell (`electron/main.js`):** Spawns and supervises the local FastAPI backend (`studio-backend.exe` in packaged builds, `uvicorn` in dev), resolves port conflicts (`8765`–`8774`), persists window/port config in `%APPDATA%\studio-al-shayeb\studio-config.json`, and loads the static Next.js UI.
2. **Backend Engine (`backend/app/`):** FastAPI (`127.0.0.1`) exposing REST endpoints, `/ws/studio` (UI state push), `/ws/overlays` (OBS overlay push), `/overlays/*` static HTML/CSS/JS, SQLite WAL persistence, and async OBS WebSocket v5 client.
3. **Frontend & Graphics (`frontend/out/` & `backend/overlays/`):** Static Next.js TypeScript MCR UI + 9 standalone 1920×1080 browser overlays.

## 2. Communication Boundaries

- **Frontend ↔ Backend (HTTP REST):** `frontend/src/lib/api.ts` reads `?apiPort=` query param passed by Electron (default `8765`) and calls `http://127.0.0.1:<port>/api/*`.
- **Frontend ↔ Backend (WebSocket):** `/ws/studio` pushes `obs_state`, `arena_updated`, `overlays_updated`, `ranking_updated`, `live_event`, `live_provider_status`, and `analyst_updated`.
- **Backend ↔ Overlays (WebSocket):** `/ws/overlays` pushes `overlay_state` and `ranking_updated` to `backend/overlays/overlay-client.js`.
- **Backend ↔ OBS Studio (WebSocket v5):** `ObsClient` (`backend/app/obs_client.py`) connects to `ws://127.0.0.1:4455` using OpCode `0` (Hello), `1` (Identify with optional SHA-256 challenge), `2` (Identified), `5` (Events), `6` (Request), `7` (RequestResponse).

## 3. Architecture Diagrams

- [System Architecture](diagrams/01_system_architecture.mmd)
- [Process Architecture](diagrams/02_process_architecture.mmd)
- [Backend Components](diagrams/03_backend_components.mmd)
- [Broadcast Data Flow](diagrams/05_broadcast_data_flow.mmd)
- [Electron Startup & Shutdown](diagrams/09_electron_startup_shutdown.mmd)
- [External Integration Boundaries](diagrams/10_external_integration_boundaries.mmd)
