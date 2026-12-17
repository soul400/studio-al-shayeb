# 08 — External Integrations and Providers

Every external integration is modular and optional. Core local workflows operate without external credentials.

## 1. OBS Studio (`obs-websocket` v5)
- **Implementation:** `ObsClient` in `backend/app/obs_client.py` (`websockets` library, default `ws://127.0.0.1:4455`).
- **Authentication:** SHA-256 challenge-response (`OpCode 0` -> `1` -> `2`) using `OBS_WS_PASSWORD`.
- **Supported Commands:** `GetVersion`, `GetSceneList`, `GetStudioModeEnabled`, `SetStudioModeEnabled`, `SetPreviewScene`, `SetCurrentProgramScene`, `TriggerStudioModeTransition`, `GetVirtualCamStatus`, `ToggleVirtualCam`, `GetInputList`, `SetInputMute`, `SetInputVolume`, `SetInputSettings`, `PressInputPropertiesButton` (`refreshnocache`).
- **Failure Handling:** Connection failures set `obs_state.connected = False` and populate `last_error` without crashing FastAPI.
- **Verification Status:** **IMPLEMENTED — NOT VERIFIED LIVE** (OBS `32.2.2` had `server_enabled: false` on the dev host).

## 2. TikTok LIVE Video & Audio Boundary
- **Video Sources:** Handled via `VideoSourceProvider` (`backend/app/services/arena.py`) — distinct from LIVE chat/gift event ingestion. Embedded OBS Browser Sources can hit TikTok CAPTCHAs; `WindowCaptureProvider` + Windows WASAPI audio capture is provided as an alternative. **4 real simultaneous LIVE streams remain UNVERIFIED.**
- **TikTok LIVE Studio (`1.41.2`):** Closed desktop client with no local API. OBS Virtual Camera outputs **video only**; audio requires **VB-Audio Virtual Cable** (currently **NOT INSTALLED** on dev host -> **BLOCKED**), or a Direct RTMP Stream Key.

## 3. EulerStream Community (`EulerStreamCommunityProvider`)
- **Implementation:** `backend/app/services/live_events.py` connecting to `wss://ws.eulerstream.com?uniqueId={room}&apiKey={key}` using server-side `EULERSTREAM_API_KEY`.
- **Quotas (Verified/Documented):** Anonymous `/webcast/rate_limits` verified at `100/day, 30/hr, 5/min` (`200 OK`); free Community account key documented at `2,500 req/day, 25 WS`. `/webcast/rankings` returned `401 Unauthorized` (Business plan required).
- **Verification Status:** **ADAPTER IMPLEMENTED — LIVE ROOM EVENTS NOT TESTED** (no `EULERSTREAM_API_KEY` or authorized live `@handle` supplied).

## 4. TikTools (`TikToolsProvider`)
- **Implementation:** Evaluation-only stub in `backend/app/services/live_events.py`. Unauthenticated `/webcast/rankings` & `/webcast/leaderboard` returned `403 Forbidden`. Sandbox is a 7-day temporary key; permanent unmasked A1 League requires Ultra (~\$149/mo). Never a permanent dependency.

## 5. Optional Ollama (`optional_ollama_summary`)
- **Implementation:** `backend/app/services/matches.py` calling `OLLAMA_URL/api/generate` when `OLLAMA_ENABLED=true`. Fails gracefully if unreachable. **NOT VERIFIED LIVE.**
