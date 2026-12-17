# 03 — Technology Stack and Dependencies

All versions below are verified directly from `frontend/package.json`, `electron/package.json`, `backend/requirements.txt`, and the local Windows build environment.

## 1. Backend & Packaging (Python)

| Technology | Verified Version / Requirement | Role & Location |
| :--- | :--- | :--- |
| **Python** | `3.11.0` (bundled via PyInstaller in release) | Core backend runtime (`backend/`) |
| **FastAPI** | `0.136.1` (`>=0.115.0` in `requirements.txt`) | REST API, WebSockets, StaticFiles (`/overlays`) (`backend/app/main.py`) |
| **Uvicorn** | `0.46.0` (`>=0.30.0`) | ASGI server (`backend/run_server.py`) |
| **Pydantic / pydantic-settings** | `2.13.3` / `2.14.1` | Request validation & `.env` settings (`backend/app/config.py`) |
| **SQLite (stdlib `sqlite3`)** | Built-in Python `3.11.0` | Local WAL persistence (`backend/app/db.py`) |
| **websockets** | `15.0.1` (`>=13.0`) | OBS WebSocket v5 & EulerStream WS (`obs_client.py`, `live_events.py`) |
| **httpx** | `0.28.1` (`>=0.27.0`) | Optional local Ollama HTTP client (`backend/app/services/matches.py`) |
| **python-dotenv** | `1.2.2` (`>=1.0.0`) | `.env` loading |
| **PyInstaller** | `6.14.1` | Packages `studio-backend.exe` (`--onedir`) without requiring Python on target PC |
| **pytest / pytest-asyncio** | `9.2.0` / `1.5.0` | Backend unit & integration tests (`backend/tests/test_core.py`) |

## 2. Frontend & Desktop Shell (Node.js)

| Technology | Manifest Version | Role & Location |
| :--- | :--- | :--- |
| **Node.js** | `v26.13.0` (build host) | Frontend & Electron build tooling |
| **Next.js** | `15.1.0` | Static-exported (`output: 'export'`) React framework (`frontend/next.config.mjs`) |
| **React / React-DOM** | `19.0.0` | MCR UI components (`frontend/src/components/*.tsx`) |
| **TypeScript** | `^5.7.2` | Strict type checking (`frontend/tsconfig.json`) |
| **lucide-react** | `^0.460.0` | Utilitarian 12–16px broadcast icons |
| **Electron** | `^33.2.0` (packaged `33.4.11`) | Windows desktop container (`electron/main.js`, `electron/preload.js`) |
| **electron-builder** | `^25.1.8` (CLI `26.18.0`) | NSIS Windows installer (`dist-win/STUDIO AL-SHAYEB Setup 1.0.0.exe`) |

## 3. QA & Optional External Tools

- **Playwright (`1.59.0`):** Used during Visual QA to capture 1920×1080 screenshots of the UI and overlays.
- **OBS Studio (`32.2.2`):** External production engine (`obs-websocket` v5 on `ws://127.0.0.1:4455`).
- **TikTok LIVE Studio (`1.41.2`):** External broadcast destination (installed locally; audio bridge requires VB-Audio Virtual Cable).
- **Ollama:** Optional local LLM HTTP server (`http://127.0.0.1:11434`, disabled by default).
