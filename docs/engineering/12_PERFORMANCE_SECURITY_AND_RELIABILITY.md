# 12 — Performance, Security and Reliability

## 1. Hardware Profile & Resource Constraints

- **Validated Host:** Windows 11 Home (`Build 26300`), Intel Core i7-13620H, **`15.71 GB` RAM**, NVIDIA GeForce RTX 3050 Laptop GPU (`4096 MiB` VRAM).
- **Observed Baseline:** `14.01–14.28 GB / 15.71 GB` RAM used (`~89–91%`) during inspection and QA.

## 2. Implemented Safeguards

- **Lazy Source Activation (`arena.py`):** Inactive slots (`is_active=0`) do not run video decoders; `deactivate()` resets OBS Browser Source URL to `about:blank` with `shutdown: True`.
- **Static Next.js Export:** `output: 'export'` eliminates a separate Node.js server process at runtime.
- **Bounded Event Queue (`live_events.py`):** `LiveEventManager._events` uses `collections.deque(maxlen=250)`.
- **SQLite WAL & Data Integrity:** `WAL` mode supports concurrent reads during writes; `ranking_snapshots` are immutable (`revision` + `ranking_audit_log`), and `compute_freshness()` prevents stale manual entries from appearing live.
- **Local-Only Networking:** FastAPI binds strictly to `127.0.0.1` (`electron/main.js` resolves ports `8765`–`8774`).
- **Secret Hygiene:** `EULERSTREAM_API_KEY`, `TIKTOOLS_API_KEY`, and `OBS_WS_PASSWORD` are read server-side from `.env` only, never exposed to Next.js client bundles.
- **Process Isolation:** Electron kills only its own spawned backend PID via `taskkill /PID <pid> /T /F`.

## 3. Recommendations (Not Yet Implemented)

- Close heavy background applications before live 4-stream broadcasts or upgrade host RAM to `32 GB`.
- Add automated rotating file logs (`logging.handlers.RotatingFileHandler`) in `%APPDATA%\studio-al-shayeb\logs\` for field diagnostics.
- Add code signing certificate for `STUDIO AL-SHAYEB Setup 1.0.0.exe` to avoid Windows SmartScreen warnings on third-party PCs.
