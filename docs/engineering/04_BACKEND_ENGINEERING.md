# 04 — Backend Engineering Reference

## 1. Directory Structure (`backend/`)

- `backend/run_server.py`: PyInstaller standalone entrypoint (`uvicorn.run(app, host, port)`).
- `backend/app/config.py`: `Settings(BaseSettings)` resolving `BASE_DIR` (`sys._MEIPASS` when frozen) and loading `.env`.
- `backend/app/db.py`: `init_db()`, `get_conn()` context manager, WAL setup, additive migrations, and initial seed rows.
- `backend/app/ws_hub.py`: `WsHub` managing `/ws/studio` and `/ws/overlays` connections with `1.5s` send timeout.
- `backend/app/obs_client.py`: `ObsClient` & `ObsState` implementing OBS WebSocket v5 (`op`: `0`, `1`, `2`, `5`, `6`, `7`).
- `backend/app/services/arena.py`: `VideoSourceProvider` implementations + 4-slot CRUD, lazy `set_slot_active()`, and `reorder_arena_slots()`.
- `backend/app/services/rankings.py`: Competitor registry, `publish_snapshot()`, `parse_bulk_entries()`, delta computation, `ranking_audit_log`, and `compute_freshness()`.
- `backend/app/services/matches.py`: Match CRUD, `update_match_state()`, `match_notes`, `generate_deterministic_insights()`, `acknowledge_alert()`, and `optional_ollama_summary()`.
- `backend/app/services/live_events.py`: `LiveEventProvider` ABC, `SimulationEventProvider`, `EulerStreamCommunityProvider`, `TikToolsProvider`, and `LiveEventManager` (`deque(maxlen=250)`).
- `backend/app/services/telemetry.py`: `get_host_telemetry()` via Windows `GlobalMemoryStatusEx` and `nvidia-smi`.
- `backend/app/main.py`: FastAPI app, `lifespan` (`init_db` on startup; `live_event_manager.stop_all()` + `obs_client.disconnect()` on shutdown), CORS, `/overlays` static mount, and all 44 routes.

## 2. Complete HTTP & WebSocket Endpoint Inventory

All endpoints run locally on `127.0.0.1` without user authentication (local single-operator desktop app).

| Method | Route | Purpose | Service / Module |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Readiness probe (`status`, `obs_connected`, `timestamp_utc`) | `main.py` |
| `GET` | `/api/system/telemetry` | Host RAM & NVIDIA VRAM/GPU pressure | `telemetry.py` |
| `GET` | `/api/obs/state` | Current `ObsState` snapshot | `obs_client.py` |
| `POST` | `/api/obs/connect` | Connect to OBS WebSocket v5 (`ObsConnectBody`) | `obs_client.py` |
| `POST` | `/api/obs/disconnect` | Disconnect OBS WebSocket | `obs_client.py` |
| `POST` | `/api/obs/studio-mode` | Enable/disable Studio Mode (`StudioModeBody`) | `obs_client.py` |
| `POST` | `/api/obs/preview` | Set preview scene (`SceneSelectBody`) | `obs_client.py` |
| `POST` | `/api/obs/program` | Set program scene (`SceneSelectBody`) | `obs_client.py` |
| `POST` | `/api/obs/transition` | Trigger Studio Mode transition | `obs_client.py` |
| `POST` | `/api/obs/virtual-cam/toggle` | Toggle OBS Virtual Camera | `obs_client.py` |
| `POST` | `/api/obs/emergency` | Cut to `OBS_EMERGENCY_SCENE` & mute all 4 arena inputs | `obs_client.py`, `db.py` |
| `GET` | `/api/arena/slots` | List all 4 Arena slots | `arena.py` |
| `PUT` | `/api/arena/slots/{slot_index}` | Update slot config (`ArenaSlotUpdateBody`) | `arena.py` |
| `POST` | `/api/arena/slots/{slot_index}/activate` | Lazy-activate slot via `VideoSourceProvider` | `arena.py` |
| `POST` | `/api/arena/slots/{slot_index}/deactivate` | Deactivate slot & release decoder (`about:blank`) | `arena.py` |
| `DELETE` | `/api/arena/slots/{slot_index}` | Deactivate and clear slot | `arena.py` |
| `POST` | `/api/arena/slots/reorder` | Swap two slots (`ArenaReorderBody`) | `arena.py` |
| `POST` | `/api/arena/slots/{slot_index}/audio` | Set slot mute / `volume_db` (`ArenaAudioBody`) | `main.py`, `obs_client.py` |
| `POST` | `/api/arena/slots/{slot_index}/refresh` | Refresh OBS Browser Source (`refreshnocache`) | `obs_client.py` |
| `GET` | `/api/competitors` | List registered competitors | `rankings.py` |
| `POST` | `/api/competitors` | Create/update competitor (`CompetitorBody`) | `rankings.py` |
| `DELETE` | `/api/competitors/{competitor_id}` | Delete unreferenced competitor | `rankings.py` |
| `GET` | `/api/rankings/latest` | Latest current snapshot + entries + freshness (`board_type`) | `rankings.py` |
| `GET` | `/api/rankings/snapshot/{snapshot_id}` | Historical snapshot by ID | `rankings.py` |
| `POST` | `/api/rankings/bulk-parse` | Parse bulk text into competitor IDs + entries (`BulkParseBody`) | `rankings.py` |
| `GET` | `/api/rankings/history` | List historical snapshots (`board_type`, `limit`) | `rankings.py` |
| `GET` | `/api/rankings/audit` | List `ranking_audit_log` entries | `rankings.py` |
| `POST` | `/api/rankings/publish` | Publish snapshot or correction revision (`PublishSnapshotBody`) | `rankings.py` |
| `GET` | `/api/matches` | List matches | `matches.py` |
| `POST` | `/api/matches` | Create match (`CreateMatchBody`) | `matches.py` |
| `GET` | `/api/matches/{match_id}` | Match details, competitor ranks, and notes | `matches.py` |
| `PATCH` | `/api/matches/{match_id}` | Update status, scores, or timer (`UpdateMatchBody`) | `matches.py` |
| `POST` | `/api/matches/{match_id}/notes` | Add persistent operator note (`MatchNoteBody`) | `matches.py` |
| `GET` | `/api/analyst/alerts` | List stored `analyst_alerts` | `matches.py` |
| `POST` | `/api/analyst/alerts/{alert_id}/ack` | Mark alert acknowledged | `matches.py` |
| `POST` | `/api/analyst/analyze` | Run deterministic insights + optional Ollama | `matches.py` |
| `GET` | `/api/live-events/status` | Active `LiveEventProvider` status | `live_events.py` |
| `GET` | `/api/live-events/recent` | Recent events from bounded buffer (`limit`) | `live_events.py` |
| `POST` | `/api/live-events/provider` | Switch/start provider (`LiveProviderBody`) | `live_events.py` |
| `POST` | `/api/live-events/stop` | Stop all LIVE event providers | `live_events.py` |
| `GET` | `/api/overlays` | List all 9 `overlay_states` | `main.py` |
| `PUT` | `/api/overlays/{overlay_key}` | Update overlay visibility/payload (`OverlayUpdateBody`) | `main.py`, `ws_hub.py` |
| `WS` | `/ws/studio` | Studio UI real-time push channel | `ws_hub.py` |
| `WS` | `/ws/overlays` | OBS Browser Source overlay push channel | `ws_hub.py` |

## 3. WebSocket Event Contracts

- **`/ws/studio`:** `{ "type": "<event>", "payload": <object> }` where `<event>` is one of: `obs_state`, `arena_updated`, `overlays_updated`, `ranking_updated`, `live_event`, `live_provider_status`, `analyst_updated`.
- **`/ws/overlays`:** Sends initial `overlay_state` for all 9 overlays on connect, then pushes `overlay_state` (`{overlay_key, visible, payload, updated_at_utc}`) and `ranking_updated`.
