# 10 — Configuration and Environment Reference

Configuration is loaded by `Settings` in `backend/app/config.py` from `backend/.env` (template: `backend/.env.example`) and environment overrides set by `electron/main.js`. **No secrets are committed to the repository.**

## Environment Variables

| Variable | Purpose | Required | Default | Component |
| :--- | :--- | :--- | :--- | :--- |
| `APP_HOST` | FastAPI bind host | Optional | `127.0.0.1` | `config.py`, `run_server.py`, `electron/main.js` |
| `APP_PORT` | FastAPI bind port | Optional | `8765` | `config.py`, `run_server.py`, `electron/main.js` |
| `DB_PATH` | SQLite WAL database file path | Optional | `./data/studio_alshayeb.db` (dev) / `%APPDATA%\studio-al-shayeb\data\studio_alshayeb.db` (packaged) | `config.py`, `db.py`, `electron/main.js` |
| `OBS_WS_URL` | OBS WebSocket v5 URL | Optional | `ws://127.0.0.1:4455` | `config.py`, `obs_client.py` |
| `OBS_WS_PASSWORD` | OBS WebSocket v5 password | Optional | `""` | `config.py`, `obs_client.py` |
| `OBS_EMERGENCY_SCENE` | Target OBS scene for Emergency cut | Optional | `[SYS] EMERGENCY_SLATE` | `config.py`, `obs_client.py` |
| `EULERSTREAM_API_KEY` | Server-side EulerStream Community key | Optional | `""` | `config.py`, `live_events.py` |
| `TIKTOOLS_API_KEY` | Server-side TikTools Sandbox eval key | Optional | `""` | `config.py`, `live_events.py` |
| `OLLAMA_ENABLED` | Enable optional local Ollama AI | Optional | `false` | `config.py`, `matches.py` |
| `OLLAMA_URL` | Local Ollama HTTP endpoint | Optional | `http://127.0.0.1:11434` | `config.py`, `matches.py` |
| `OLLAMA_MODEL` | Local Ollama model name | Optional | `qwen2.5:7b` | `config.py`, `matches.py` |
| `NEXT_PUBLIC_API_BASE` | Fallback API base URL for web dev | Optional | `http://127.0.0.1:8765` | `frontend/src/lib/api.ts` |

## Persistent Local Files (Windows Release)
- `%APPDATA%\studio-al-shayeb\studio-config.json` — Electron window bounds and last `backendPort`.
- `%APPDATA%\studio-al-shayeb\data\studio_alshayeb.db` — SQLite WAL database.
