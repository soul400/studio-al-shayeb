"""FastAPI entrypoint for STUDIO AL-SHAYEB local broadcast control backend."""
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import BASE_DIR, settings
from .db import get_conn, init_db, utc_now_iso
from .obs_client import ObsClient
from .services.arena import (
    clear_arena_slot,
    list_arena_slots,
    reorder_arena_slots,
    set_slot_active,
    update_arena_slot,
)
from .services.live_events import LiveEventManager
from .services.matches import (
    acknowledge_alert,
    add_match_note,
    create_match,
    generate_deterministic_insights,
    get_match_detail,
    list_alerts,
    list_matches,
    optional_ollama_summary,
    update_match_state,
)
from .services.rankings import (
    delete_competitor,
    get_latest_snapshot,
    get_snapshot_by_id,
    list_audit_log,
    list_competitors,
    list_snapshot_history,
    parse_bulk_entries,
    publish_snapshot,
    upsert_competitor,
)
from .services.telemetry import get_host_telemetry
from .services.toktikhq import (
    ToktikHQError,
    check_live_status,
    fetch_creator_playback,
    sync_official_rankings,
)
from .ws_hub import ws_hub


async def _on_obs_state(state: dict[str, Any]) -> None:
    await ws_hub.broadcast_studio("obs_state", state)


async def _on_live_event(ev: dict[str, Any]) -> None:
    await ws_hub.broadcast_studio("live_event", ev)


obs_client = ObsClient(on_state_change=_on_obs_state)
live_event_manager = LiveEventManager(on_event=_on_live_event)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _load_local_settings()
    yield
    await live_event_manager.stop_all()
    await obs_client.disconnect()


from .secret_store import is_protected_secret, protect_secret, unprotect_secret

SECRET_SETTING_KEYS = {
    "obs_ws_password",
    "eulerstream_api_key",
    "tiktools_api_key",
    "toktikhq_api_key",
}


def _load_local_settings() -> None:
    # DPAPI is available on the supported Windows desktop target. Do not
    # silently ignore decryption/migration errors: that could leave the app
    # running with missing credentials while appearing healthy.
    with get_conn() as conn:
        rows = conn.execute("SELECT setting_key, setting_value FROM local_settings").fetchall()
        mapping = {r["setting_key"]: r["setting_value"] for r in rows}

        for key in SECRET_SETTING_KEYS:
            value = mapping.get(key)
            if not value:
                continue
            if is_protected_secret(value):
                mapping[key] = unprotect_secret(value)
            else:
                # One-time migration of legacy plaintext values to Windows DPAPI.
                protected = protect_secret(value)
                conn.execute(
                    "UPDATE local_settings SET setting_value = ?, updated_at_utc = ? WHERE setting_key = ?",
                    (protected, utc_now_iso(), key),
                )
        conn.commit()

    if mapping.get("obs_ws_url"):
        settings.obs_ws_url = mapping["obs_ws_url"]
        obs_client.url = mapping["obs_ws_url"]
    if mapping.get("obs_ws_password"):
        settings.obs_ws_password = mapping["obs_ws_password"]
        obs_client.password = mapping["obs_ws_password"]
    if mapping.get("eulerstream_api_key"):
        settings.eulerstream_api_key = mapping["eulerstream_api_key"]
    if mapping.get("tiktools_api_key"):
        settings.tiktools_api_key = mapping["tiktools_api_key"]
    if mapping.get("toktikhq_api_key"):
        settings.toktikhq_api_key = mapping["toktikhq_api_key"]


app = FastAPI(title="STUDIO AL-SHAYEB Local Engine", version="1.0.0", lifespan=lifespan)

# The desktop UI is served from localhost during development and from
# file:// (Origin: null) in the packaged Electron shell. Avoid wildcard CORS.
LOCAL_UI_ORIGINS = [
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "null",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_UI_ORIGINS,
    # Electron serves the packaged UI from a random loopback port.
    # This is still restricted to localhost, never arbitrary remote origins.
    allow_origin_regex=r"^http://(127\\.0\\.0\\.1|localhost):[0-9]{1,5}$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

OVERLAYS_DIR = BASE_DIR / "overlays"
OVERLAYS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/overlays", StaticFiles(directory=str(OVERLAYS_DIR), html=True), name="overlays")


# --- Pydantic Schemas ---
class ObsConnectBody(BaseModel):
    url: str | None = None
    password: str | None = None


class SceneSelectBody(BaseModel):
    scene_name: str


class StudioModeBody(BaseModel):
    enabled: bool


class ObsOverlaySyncBody(BaseModel):
    scene_name: str | None = None
    overlay_keys: list[str] | None = None
    base_url: str | None = None


class ArenaSlotUpdateBody(BaseModel):
    handle: str = ""
    display_name_ar: str = ""
    source_mode: str = "browser_source"
    obs_input_name: str = ""
    stream_url: str = ""
    is_authorized: bool = False


class ArenaReorderBody(BaseModel):
    source_index: int
    target_index: int


class BulkParseBody(BaseModel):
    raw_text: str
    default_tier: str = "A1"


class UpdateMatchBody(BaseModel):
    status: str | None = None
    scores: dict[str, int] | None = None
    timer_seconds: int | None = None


class ArenaAudioBody(BaseModel):
    muted: bool | None = None
    volume_db: float | None = None


class CompetitorBody(BaseModel):
    handle: str
    display_name_ar: str
    league_tier: str = "A1"
    region: str = "MENA"
    is_authorized_source: bool = False
    notes: str = ""


class RankingEntryItem(BaseModel):
    competitor_id: int
    rank: int
    score: int
    entry_note: str = ""


class PublishSnapshotBody(BaseModel):
    board_type: str
    slot_hour_utc: str
    observed_at_utc: str
    entries: list[RankingEntryItem]
    source_type: str = "MANUAL"
    verification_status: str = "MANUAL_VERIFIED"
    entered_by: str = "operator"
    notes: str = ""
    correction_reason: str = ""


class CreateMatchBody(BaseModel):
    title_ar: str
    mode: str = "1V1"
    competitor_ids: list[int] = Field(default_factory=list)
    status: str = "LIVE"


class MatchNoteBody(BaseModel):
    note_text: str
    author: str = "operator"


class LiveProviderBody(BaseModel):
    provider: str
    room_handle: str = "demo_arena"


class OverlayUpdateBody(BaseModel):
    visible: bool
    payload: dict[str, Any] = Field(default_factory=dict)


class LocalSettingsBody(BaseModel):
    obs_ws_url: str | None = None
    obs_ws_password: str | None = None
    eulerstream_api_key: str | None = None
    tiktools_api_key: str | None = None
    toktikhq_api_key: str | None = None


class ToktikRankingsSyncBody(BaseModel):
    board_type: str = "MENA_HOURLY"
    region: str = "MENA"
    limit: int = 50


class ToktikLiveCheckBody(BaseModel):
    handles: list[str] = Field(default_factory=list)


# --- Health, Settings & System ---
@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "STUDIO AL-SHAYEB",
        "obs_connected": obs_client.state.connected,
        "timestamp_utc": utc_now_iso(),
    }


@app.get("/api/settings")
def get_local_settings() -> dict[str, Any]:
    return {
        "obs_ws_url": settings.obs_ws_url,
        "obs_ws_password_set": bool(settings.obs_ws_password),
        "eulerstream_api_key_set": bool(settings.eulerstream_api_key),
        "tiktools_api_key_set": bool(settings.tiktools_api_key),
        "toktikhq_api_key_set": bool(settings.toktikhq_api_key),
    }


@app.put("/api/settings")
def save_local_settings(body: LocalSettingsBody) -> dict[str, Any]:
    now = utc_now_iso()
    updates: dict[str, str] = {}
    if body.obs_ws_url is not None and body.obs_ws_url.strip():
        val = body.obs_ws_url.strip()
        settings.obs_ws_url = val
        obs_client.url = val
        updates["obs_ws_url"] = val
    if body.obs_ws_password is not None and body.obs_ws_password.strip():
        val = body.obs_ws_password.strip()
        settings.obs_ws_password = val
        obs_client.password = val
        updates["obs_ws_password"] = val
    if body.eulerstream_api_key is not None and body.eulerstream_api_key.strip():
        val = body.eulerstream_api_key.strip()
        settings.eulerstream_api_key = val
        updates["eulerstream_api_key"] = val
    if body.tiktools_api_key is not None and body.tiktools_api_key.strip():
        val = body.tiktools_api_key.strip()
        settings.tiktools_api_key = val
        updates["tiktools_api_key"] = val
    if body.toktikhq_api_key is not None and body.toktikhq_api_key.strip():
        val = body.toktikhq_api_key.strip()
        settings.toktikhq_api_key = val
        updates["toktikhq_api_key"] = val

    if updates:
        with get_conn() as conn:
            for k, v in updates.items():
                conn.execute(
                    """
                    INSERT INTO local_settings (setting_key, setting_value, updated_at_utc)
                    VALUES (?, ?, ?)
                    ON CONFLICT(setting_key) DO UPDATE SET
                        setting_value = excluded.setting_value,
                        updated_at_utc = excluded.updated_at_utc
                    """,
                    (k, protect_secret(v) if k in SECRET_SETTING_KEYS else v, now),
                )
            conn.commit()
    return get_local_settings()


@app.get("/api/system/telemetry")
def system_telemetry() -> dict[str, Any]:
    return get_host_telemetry()


# --- OBS Control ---
@app.get("/api/obs/state")
def obs_state() -> dict[str, Any]:
    return obs_client.state.to_dict()


@app.post("/api/obs/connect")
async def obs_connect(body: ObsConnectBody) -> dict[str, Any]:
    return await obs_client.connect(url=body.url, password=body.password)


@app.post("/api/obs/disconnect")
async def obs_disconnect() -> dict[str, Any]:
    await obs_client.disconnect()
    await ws_hub.broadcast_studio("obs_state", obs_client.state.to_dict())
    return obs_client.state.to_dict()


@app.post("/api/obs/studio-mode")
async def obs_studio_mode(body: StudioModeBody) -> dict[str, Any]:
    try:
        return await obs_client.set_studio_mode(body.enabled)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/obs/preview")
async def obs_preview(body: SceneSelectBody) -> dict[str, Any]:
    try:
        return await obs_client.set_preview_scene(body.scene_name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/obs/program")
async def obs_program(body: SceneSelectBody) -> dict[str, Any]:
    try:
        return await obs_client.set_program_scene(body.scene_name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/obs/transition")
async def obs_transition() -> dict[str, Any]:
    try:
        return await obs_client.trigger_transition()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/obs/virtual-cam/toggle")
async def obs_virtual_cam() -> dict[str, Any]:
    try:
        return await obs_client.toggle_virtual_cam()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/obs/overlays/sync")
async def obs_sync_overlays(body: ObsOverlaySyncBody) -> dict[str, Any]:
    if not obs_client.state.connected:
        raise HTTPException(status_code=400, detail="OBS Studio is not connected.")

    target_scene = (
        body.scene_name
        or obs_client.state.preview_scene
        or obs_client.state.program_scene
        or (obs_client.state.scenes[0] if obs_client.state.scenes else "")
    )
    if not target_scene:
        raise HTTPException(status_code=400, detail="No target OBS scene available.")

    with get_conn() as conn:
        available_keys = [
            r["overlay_key"]
            for r in conn.execute("SELECT overlay_key FROM overlay_states ORDER BY overlay_key").fetchall()
        ]

    if body.overlay_keys:
        requested = [k for k in body.overlay_keys if k in available_keys]
    else:
        requested = available_keys

    if not requested:
        raise HTTPException(status_code=400, detail="No valid overlay keys specified.")

    base = (body.base_url or f"http://{settings.app_host}:{settings.app_port}").rstrip("/")
    results: list[dict[str, str]] = []
    try:
        for key in requested:
            input_name = f"[AL-SHAYEB] {key}"
            url = f"{base}/overlays/{key}.html"
            action = await obs_client.upsert_browser_source(
                scene_name=target_scene,
                input_name=input_name,
                url=url,
            )
            try:
                await obs_client.set_scene_item_transform(
                    target_scene, input_name, 0, 0, 1920, 1080, bounds_type="OBS_BOUNDS_STRETCH"
                )
                await obs_client.refresh_browser_input(input_name)
            except Exception:
                pass
            results.append({"overlay_key": key, "input_name": input_name, "url": url, "action": action})
        state = await obs_client.refresh_state()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {"scene_name": target_scene, "results": results, "state": state}


@app.post("/api/obs/arena/arrange")
async def obs_arrange_arena(body: SceneSelectBody | None = None) -> dict[str, Any]:
    if not obs_client.state.connected:
        raise HTTPException(status_code=400, detail="OBS Studio is not connected.")
    target_scene = (
        (body.scene_name if body else "")
        or obs_client.state.preview_scene
        or obs_client.state.program_scene
        or (obs_client.state.scenes[0] if obs_client.state.scenes else "")
    )
    if not target_scene:
        raise HTTPException(status_code=400, detail="No target OBS scene available.")
    try:
        results = await obs_client.arrange_arena_grid(target_scene, list_arena_slots())
        state = await obs_client.refresh_state()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"scene_name": target_scene, "results": results, "state": state}


@app.post("/api/obs/emergency")
async def obs_emergency() -> dict[str, Any]:
    if not obs_client.state.connected:
        raise HTTPException(status_code=503, detail="OBS Studio is not connected; emergency slate was not activated.")

    with get_conn() as conn:
        inputs = [
            r["obs_input_name"]
            for r in conn.execute("SELECT obs_input_name FROM arena_slots").fetchall()
            if r["obs_input_name"]
        ]

    try:
        state = await obs_client.trigger_emergency_slate(inputs)
    except Exception as exc:
        # Do not update the local mute flags or claim the emergency state
        # unless OBS confirms the requested actions.
        raise HTTPException(status_code=502, detail=f"OBS emergency activation failed: {exc}") from exc

    with get_conn() as conn:
        conn.execute(
            "UPDATE arena_slots SET muted = 1, updated_at_utc = ?",
            (utc_now_iso(),),
        )
        conn.commit()

    await ws_hub.broadcast_studio("obs_state", state)
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return state


# --- Multi-LIVE Arena (4 Slots) ---
@app.get("/api/arena/slots")
def api_list_arena_slots() -> list[dict[str, Any]]:
    return list_arena_slots()


@app.put("/api/arena/slots/{slot_index}")
async def api_update_arena_slot(slot_index: int, body: ArenaSlotUpdateBody) -> dict[str, Any]:
    try:
        row = update_arena_slot(
            slot_index=slot_index,
            handle=body.handle,
            display_name_ar=body.display_name_ar,
            source_mode=body.source_mode,
            obs_input_name=body.obs_input_name,
            stream_url=body.stream_url,
            is_authorized=body.is_authorized,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if row.get("is_active"):
        try:
            row = await set_slot_active(slot_index, True, obs_client)
        except Exception:
            pass
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return row


@app.post("/api/arena/slots/{slot_index}/activate")
async def api_activate_arena_slot(slot_index: int) -> dict[str, Any]:
    try:
        row = await set_slot_active(slot_index, True, obs_client)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if row.get("is_active"):
        try:
            row = await set_slot_active(slot_index, True, obs_client)
        except Exception:
            pass
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return row


@app.post("/api/arena/slots/{slot_index}/deactivate")
async def api_deactivate_arena_slot(slot_index: int) -> dict[str, Any]:
    try:
        row = await set_slot_active(slot_index, False, obs_client)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if row.get("is_active"):
        try:
            row = await set_slot_active(slot_index, True, obs_client)
        except Exception:
            pass
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return row


@app.delete("/api/arena/slots/{slot_index}")
async def api_clear_arena_slot(slot_index: int) -> dict[str, Any]:
    try:
        await set_slot_active(slot_index, False, obs_client)
        row = clear_arena_slot(slot_index)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if row.get("is_active"):
        try:
            row = await set_slot_active(slot_index, True, obs_client)
        except Exception:
            pass
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return row


@app.post("/api/arena/slots/reorder")
async def api_reorder_arena_slots(body: ArenaReorderBody) -> list[dict[str, Any]]:
    try:
        slots = reorder_arena_slots(body.source_index, body.target_index)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await ws_hub.broadcast_studio("arena_updated", slots)
    return slots


@app.post("/api/arena/slots/{slot_index}/audio")
async def update_arena_audio(slot_index: int, body: ArenaAudioBody) -> dict[str, Any]:
    if slot_index not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="slot_index must be 1..4")
    with get_conn() as conn:
        slot = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())
        muted = slot["muted"] if body.muted is None else int(body.muted)
        vol = slot["volume_db"] if body.volume_db is None else float(body.volume_db)
        conn.execute(
            "UPDATE arena_slots SET muted = ?, volume_db = ?, updated_at_utc = ? WHERE slot_index = ?",
            (muted, vol, utc_now_iso(), slot_index),
        )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())
    if obs_client.state.connected and updated["obs_input_name"]:
        try:
            if body.muted is not None:
                await obs_client.set_input_mute(updated["obs_input_name"], bool(body.muted))
            if body.volume_db is not None:
                await obs_client.set_input_volume_db(updated["obs_input_name"], float(body.volume_db))
        except Exception:
            pass
    await ws_hub.broadcast_studio("arena_updated", list_arena_slots())
    return updated


@app.post("/api/arena/slots/{slot_index}/refresh")
async def refresh_arena_slot(slot_index: int) -> dict[str, Any]:
    if slot_index not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="slot_index must be 1..4")
    with get_conn() as conn:
        slot = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())
    if obs_client.state.connected and slot["obs_input_name"]:
        try:
            await obs_client.refresh_browser_input(slot["obs_input_name"])
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "refreshed", "slot_index": slot_index}


# --- Competitors & Ranking Center ---
@app.get("/api/competitors")
def api_list_competitors() -> list[dict[str, Any]]:
    return list_competitors()


@app.post("/api/competitors")
def api_upsert_competitor(body: CompetitorBody) -> dict[str, Any]:
    try:
        return upsert_competitor(**body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/competitors/{competitor_id}")
def api_delete_competitor(competitor_id: int) -> dict[str, Any]:
    try:
        delete_competitor(competitor_id)
        return {"deleted": competitor_id}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/rankings/latest")
def api_latest_ranking(board_type: str = "MENA_HOURLY") -> dict[str, Any]:
    return get_latest_snapshot(board_type)


@app.get("/api/rankings/snapshot/{snapshot_id}")
def api_get_snapshot(snapshot_id: int) -> dict[str, Any]:
    try:
        return get_snapshot_by_id(snapshot_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/rankings/bulk-parse")
def api_bulk_parse_ranking(body: BulkParseBody) -> list[dict[str, Any]]:
    try:
        return parse_bulk_entries(body.raw_text, default_tier=body.default_tier)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/rankings/history")
def api_ranking_history(board_type: str = "MENA_HOURLY", limit: int = 24) -> list[dict[str, Any]]:
    return list_snapshot_history(board_type, limit=limit)


@app.get("/api/rankings/audit")
def api_ranking_audit(limit: int = 30) -> list[dict[str, Any]]:
    return list_audit_log(limit=limit)


@app.post("/api/rankings/publish")
async def api_publish_ranking(body: PublishSnapshotBody) -> dict[str, Any]:
    try:
        result = publish_snapshot(
            board_type=body.board_type,
            slot_hour_utc=body.slot_hour_utc,
            observed_at_utc=body.observed_at_utc,
            entries=[e.model_dump() for e in body.entries],
            source_type=body.source_type,
            verification_status=body.verification_status,
            entered_by=body.entered_by,
            notes=body.notes,
            correction_reason=body.correction_reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await ws_hub.broadcast_studio("ranking_updated", result)
    # Also update leaderboard overlay payload if visible or cached
    await ws_hub.broadcast_overlay("ranking_updated", result)
    return result


# --- TokTik HQ External API Integration ---
@app.post("/api/rankings/sync/toktikhq")
async def api_sync_rankings_toktikhq(body: ToktikRankingsSyncBody) -> dict[str, Any]:
    try:
        result = await sync_official_rankings(
            board_type=body.board_type,
            region=body.region,
            limit=body.limit,
        )
    except ToktikHQError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await ws_hub.broadcast_studio("ranking_updated", result)
    await ws_hub.broadcast_overlay("ranking_updated", result)
    return result


@app.post("/api/toktikhq/live-check")
async def api_toktikhq_live_check(body: ToktikLiveCheckBody) -> dict[str, Any]:
    handles = body.handles or [s["handle"] for s in list_arena_slots() if s.get("handle")]
    if not handles:
        raise HTTPException(status_code=400, detail="لا توجد حسابات معينة في الساحة لفحصها.")
    try:
        return await check_live_status(handles)
    except ToktikHQError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))


@app.get("/api/toktikhq/playback/{uid_or_handle}")
async def api_toktikhq_playback(uid_or_handle: str) -> dict[str, Any]:
    try:
        return await fetch_creator_playback(uid_or_handle)
    except ToktikHQError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))


# --- Match Analysis & AI Analyst ---
@app.get("/api/matches")
def api_list_matches() -> list[dict[str, Any]]:
    return list_matches()


@app.post("/api/matches")
def api_create_match(body: CreateMatchBody) -> dict[str, Any]:
    try:
        return create_match(**body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/matches/{match_id}")
def api_match_detail(match_id: int) -> dict[str, Any]:
    try:
        return get_match_detail(match_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.patch("/api/matches/{match_id}")
def api_update_match(match_id: int, body: UpdateMatchBody) -> dict[str, Any]:
    try:
        return update_match_state(match_id, status=body.status, scores=body.scores, timer_seconds=body.timer_seconds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/matches/{match_id}/notes")
def api_add_match_note(match_id: int, body: MatchNoteBody) -> dict[str, Any]:
    try:
        return add_match_note(match_id, body.note_text, body.author)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/analyst/alerts")
def api_list_alerts(limit: int = 30) -> list[dict[str, Any]]:
    return list_alerts(limit=limit)


@app.post("/api/analyst/alerts/{alert_id}/ack")
def api_ack_alert(alert_id: int) -> dict[str, Any]:
    try:
        return acknowledge_alert(alert_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/analyst/analyze")
async def api_run_analyst() -> dict[str, Any]:
    alerts = generate_deterministic_insights()
    ollama = await optional_ollama_summary()
    await ws_hub.broadcast_studio("analyst_updated", {"alerts": list_alerts(), "ollama": ollama})
    return {"generated": alerts, "ollama": ollama}


# --- LIVE Events Adapter ---
@app.get("/api/live-events/status")
def api_live_events_status() -> dict[str, Any]:
    return live_event_manager.get_status()


@app.get("/api/live-events/recent")
def api_live_events_recent(limit: int = 50) -> list[dict[str, Any]]:
    return live_event_manager.get_events(limit=limit)


@app.post("/api/live-events/provider")
async def api_switch_live_provider(body: LiveProviderBody) -> dict[str, Any]:
    try:
        st = await live_event_manager.switch_provider(body.provider, body.room_handle)
        await ws_hub.broadcast_studio("live_provider_status", st)
        return st
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/live-events/stop")
async def api_stop_live_provider() -> dict[str, Any]:
    st = await live_event_manager.stop_all()
    await ws_hub.broadcast_studio("live_provider_status", st)
    return st


# --- Broadcast Graphics Overlays ---
@app.get("/api/overlays")
def api_list_overlays() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM overlay_states ORDER BY overlay_key ASC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["visible"] = bool(d["visible"])
            d["payload"] = json.loads(d.pop("payload_json", "{}"))
            out.append(d)
        return out


@app.put("/api/overlays/{overlay_key}")
async def api_update_overlay(overlay_key: str, body: OverlayUpdateBody) -> dict[str, Any]:
    now = utc_now_iso()
    payload_str = json.dumps(body.payload, ensure_ascii=False)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO overlay_states (overlay_key, visible, payload_json, updated_at_utc)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(overlay_key) DO UPDATE SET
                visible = excluded.visible,
                payload_json = excluded.payload_json,
                updated_at_utc = excluded.updated_at_utc
            """,
            (overlay_key, int(body.visible), payload_str, now),
        )
        conn.commit()
    state = {"overlay_key": overlay_key, "visible": body.visible, "payload": body.payload, "updated_at_utc": now}
    await ws_hub.broadcast_overlay("overlay_state", state)
    await ws_hub.broadcast_studio("overlays_updated", api_list_overlays())
    return state


# --- WebSockets ---
@app.websocket("/ws/studio")
async def ws_studio(ws: WebSocket) -> None:
    await ws_hub.connect_studio(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await ws_hub.disconnect_studio(ws)


@app.websocket("/ws/overlays")
async def ws_overlays(ws: WebSocket) -> None:
    await ws_hub.connect_overlay(ws)
    try:
        # Push initial state for all overlays
        for ov in api_list_overlays():
            await ws.send_text(json.dumps({"type": "overlay_state", "payload": ov}, ensure_ascii=False))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await ws_hub.disconnect_overlay(ws)
