"""Async OBS WebSocket v5 client for Studio Mode, Scenes, Audio, and Virtual Camera."""
import asyncio
import base64
import hashlib
import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

import websockets

from .config import settings
from .db import utc_now_iso


@dataclass
class ObsState:
    connected: bool = False
    obs_version: str = ""
    ws_version: str = ""
    studio_mode: bool = False
    program_scene: str = ""
    preview_scene: str = ""
    virtual_cam_active: bool = False
    emergency_active: bool = False
    scenes: list[str] = field(default_factory=list)
    inputs: list[dict[str, Any]] = field(default_factory=list)
    last_error: str = ""
    updated_at_utc: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "obs_version": self.obs_version,
            "ws_version": self.ws_version,
            "studio_mode": self.studio_mode,
            "program_scene": self.program_scene,
            "preview_scene": self.preview_scene,
            "virtual_cam_active": self.virtual_cam_active,
            "emergency_active": self.emergency_active,
            "scenes": self.scenes,
            "inputs": self.inputs,
            "last_error": self.last_error,
            "updated_at_utc": self.updated_at_utc,
        }


class ObsClient:
    def __init__(
        self,
        url: str | None = None,
        password: str | None = None,
        on_state_change: Callable[[dict[str, Any]], Coroutine[Any, Any, None]] | None = None,
    ) -> None:
        self.url = url or settings.obs_ws_url
        self.password = password if password is not None else settings.obs_ws_password
        self.on_state_change = on_state_change
        self.state = ObsState(updated_at_utc=utc_now_iso())
        self._ws: Any = None
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
        self._recv_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()

    async def connect(self, url: str | None = None, password: str | None = None) -> dict[str, Any]:
        if url:
            self.url = url
        if password is not None:
            self.password = password

        await self.disconnect()
        try:
            self._ws = await asyncio.wait_for(websockets.connect(self.url), timeout=4.0)
            hello_raw = await asyncio.wait_for(self._ws.recv(), timeout=4.0)
            hello = json.loads(hello_raw)
            if hello.get("op") != 0:
                raise RuntimeError(f"Unexpected OBS hello op={hello.get('op')}")

            d = hello.get("d", {})
            self.state.ws_version = str(d.get("obsWebSocketVersion", ""))
            identify_d: dict[str, Any] = {"rpcVersion": d.get("rpcVersion", 1), "eventSubscriptions": 33}

            auth = d.get("authentication")
            if auth:
                if not self.password:
                    raise RuntimeError("OBS WebSocket requires a password (set OBS_WS_PASSWORD).")
                secret_hash = base64.b64encode(
                    hashlib.sha256((self.password + auth["salt"]).encode("utf-8")).digest()
                ).decode("utf-8")
                auth_resp = base64.b64encode(
                    hashlib.sha256((secret_hash + auth["challenge"]).encode("utf-8")).digest()
                ).decode("utf-8")
                identify_d["authentication"] = auth_resp

            await self._ws.send(json.dumps({"op": 1, "d": identify_d}))
            ident_raw = await asyncio.wait_for(self._ws.recv(), timeout=4.0)
            ident = json.loads(ident_raw)
            if ident.get("op") != 2:
                raise RuntimeError("OBS WebSocket authentication failed or rejected.")

            self.state.connected = True
            self.state.last_error = ""
            self.state.updated_at_utc = utc_now_iso()
            self._recv_task = asyncio.create_task(self._recv_loop())
            await self.refresh_state()
        except Exception as exc:
            self.state.connected = False
            self.state.last_error = str(exc)
            self.state.updated_at_utc = utc_now_iso()
            await self.disconnect(clear_error=False)
            await self._emit_state()
        return self.state.to_dict()

    async def disconnect(self, clear_error: bool = True) -> None:
        if self._recv_task:
            self._recv_task.cancel()
            try:
                await self._recv_task
            except BaseException:
                pass
            self._recv_task = None
        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(RuntimeError("OBS disconnected"))
        self._pending.clear()
        self.state.connected = False
        if clear_error:
            self.state.last_error = ""
        self.state.updated_at_utc = utc_now_iso()

    async def _recv_loop(self) -> None:
        try:
            async for raw in self._ws:
                msg = json.loads(raw)
                op = msg.get("op")
                d = msg.get("d", {})
                if op == 7:
                    req_id = d.get("requestId")
                    fut = self._pending.pop(req_id, None)
                    if fut and not fut.done():
                        fut.set_result(d)
                elif op == 5:
                    await self._handle_event(d.get("eventType", ""), d.get("eventData", {}))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.state.connected = False
            self.state.last_error = f"Connection lost: {exc}"
            self.state.updated_at_utc = utc_now_iso()
            await self._emit_state()

    async def _handle_event(self, event_type: str, data: dict[str, Any]) -> None:
        changed = False
        if event_type == "CurrentProgramSceneChanged":
            self.state.program_scene = data.get("sceneName", "")
            self.state.emergency_active = self.state.program_scene == settings.obs_emergency_scene
            changed = True
        elif event_type == "CurrentPreviewSceneChanged":
            self.state.preview_scene = data.get("sceneName", "")
            changed = True
        elif event_type == "StudioModeStateChanged":
            self.state.studio_mode = bool(data.get("studioModeEnabled", False))
            changed = True
        elif event_type == "VirtualcamStateChanged":
            self.state.virtual_cam_active = bool(data.get("outputActive", False))
            changed = True
        elif event_type in ("SceneListChanged", "InputCreated", "InputRemoved"):
            await self.refresh_state()
            return
        if changed:
            self.state.updated_at_utc = utc_now_iso()
            await self._emit_state()

    async def call(self, request_type: str, request_data: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self._ws or not self.state.connected:
            raise RuntimeError("OBS Studio is not connected.")
        req_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[req_id] = fut
        payload: dict[str, Any] = {
            "op": 6,
            "d": {"requestType": request_type, "requestId": req_id},
        }
        if request_data is not None:
            payload["d"]["requestData"] = request_data
        await self._ws.send(json.dumps(payload))
        resp = await asyncio.wait_for(fut, timeout=5.0)
        status = resp.get("requestStatus", {})
        if not status.get("result", False):
            raise RuntimeError(f"OBS {request_type} failed: {status.get('comment', status.get('code'))}")
        return resp.get("responseData", {})

    async def refresh_state(self) -> dict[str, Any]:
        if not self.state.connected:
            return self.state.to_dict()
        async with self._lock:
            ver = await self.call("GetVersion")
            self.state.obs_version = ver.get("obsVersion", "")
            scenes_resp = await self.call("GetSceneList")
            self.state.scenes = [s["sceneName"] for s in reversed(scenes_resp.get("scenes", []))]
            self.state.program_scene = scenes_resp.get("currentProgramSceneName", "") or ""
            self.state.preview_scene = scenes_resp.get("currentPreviewSceneName", "") or ""
            sm = await self.call("GetStudioModeEnabled")
            self.state.studio_mode = bool(sm.get("studioModeEnabled", False))
            try:
                vc = await self.call("GetVirtualCamStatus")
                self.state.virtual_cam_active = bool(vc.get("outputActive", False))
            except Exception:
                self.state.virtual_cam_active = False
            inputs_resp = await self.call("GetInputList")
            self.state.inputs = inputs_resp.get("inputs", [])
            self.state.emergency_active = self.state.program_scene == settings.obs_emergency_scene
            self.state.updated_at_utc = utc_now_iso()
        await self._emit_state()
        return self.state.to_dict()

    async def set_studio_mode(self, enabled: bool) -> dict[str, Any]:
        await self.call("SetStudioModeEnabled", {"studioModeEnabled": enabled})
        return await self.refresh_state()

    async def set_preview_scene(self, scene_name: str) -> dict[str, Any]:
        if not self.state.studio_mode:
            await self.call("SetStudioModeEnabled", {"studioModeEnabled": True})
        await self.call("SetPreviewScene", {"sceneName": scene_name})
        return await self.refresh_state()

    async def set_program_scene(self, scene_name: str) -> dict[str, Any]:
        await self.call("SetCurrentProgramScene", {"sceneName": scene_name})
        return await self.refresh_state()

    async def trigger_transition(self) -> dict[str, Any]:
        await self.call("TriggerStudioModeTransition")
        return await self.refresh_state()

    async def trigger_emergency_slate(self, mute_inputs: list[str]) -> dict[str, Any]:
        if not self.state.connected:
            raise RuntimeError("OBS Studio is not connected.")
        if settings.obs_emergency_scene not in self.state.scenes:
            raise RuntimeError(
                f"Emergency scene '{settings.obs_emergency_scene}' does not exist in OBS."
            )

        # Do not report success unless OBS accepts the scene switch and every
        # requested mute operation. A failed operation must remain visible.
        await self.call(
            "SetCurrentProgramScene",
            {"sceneName": settings.obs_emergency_scene},
        )
        for input_name in mute_inputs:
            await self.call(
                "SetInputMute",
                {"inputName": input_name, "inputMuted": True},
            )

        state = await self.refresh_state()
        if state.get("program_scene") != settings.obs_emergency_scene:
            raise RuntimeError("OBS did not confirm the emergency scene as Program.")
        return state

    async def set_input_mute(self, input_name: str, muted: bool) -> None:
        await self.call("SetInputMute", {"inputName": input_name, "inputMuted": muted})

    async def set_input_volume_db(self, input_name: str, volume_db: float) -> None:
        clamped = max(-100.0, min(26.0, float(volume_db)))
        await self.call("SetInputVolume", {"inputName": input_name, "inputVolumeDb": clamped})

    async def refresh_browser_input(self, input_name: str) -> None:
        await self.call("PressInputPropertiesButton", {"inputName": input_name, "propertyName": "refreshnocache"})

    async def upsert_browser_source(
        self,
        scene_name: str,
        input_name: str,
        url: str,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
        shutdown: bool = True,
    ) -> str:
        """Create a Browser Source in `scene_name`, or update its URL/settings if it already exists."""
        inputs_resp = await self.call("GetInputList")
        existing_inputs = {item.get("inputName") for item in inputs_resp.get("inputs", [])}

        if input_name not in existing_inputs:
            await self.call(
                "CreateInput",
                {
                    "sceneName": scene_name,
                    "inputName": input_name,
                    "inputKind": "browser_source",
                    "inputSettings": {
                        "url": url,
                        "width": width,
                        "height": height,
                        "fps": fps,
                        "shutdown": shutdown,
                        "reroute_audio": False,
                    },
                    "sceneItemEnabled": True,
                },
            )
            return "created"

        await self.call(
            "SetInputSettings",
            {
                "inputName": input_name,
                "inputSettings": {
                    "url": url,
                    "width": width,
                    "height": height,
                    "fps": fps,
                    "shutdown": shutdown,
                },
                "overlay": True,
            },
        )
        scene_items_resp = await self.call("GetSceneItemList", {"sceneName": scene_name})
        scene_sources = {item.get("sourceName") for item in scene_items_resp.get("sceneItems", [])}
        if input_name not in scene_sources:
            await self.call(
                "CreateSceneItem",
                {
                    "sceneName": scene_name,
                    "sourceName": input_name,
                    "sceneItemEnabled": True,
                },
            )
            return "linked"
        return "updated"

    async def set_scene_item_transform(
        self,
        scene_name: str,
        source_name: str,
        x: float,
        y: float,
        width: float,
        height: float,
        bounds_type: str = "OBS_BOUNDS_SCALE_INNER",
    ) -> None:
        resp = await self.call("GetSceneItemId", {"sceneName": scene_name, "sourceName": source_name})
        item_id = resp.get("sceneItemId")
        if item_id is None:
            return
        await self.call(
            "SetSceneItemTransform",
            {
                "sceneName": scene_name,
                "sceneItemId": int(item_id),
                "sceneItemTransform": {
                    "positionX": float(x),
                    "positionY": float(y),
                    "boundsType": bounds_type,
                    "boundsWidth": float(width),
                    "boundsHeight": float(height),
                    "boundsAlignment": 0,
                },
            },
        )

    async def arrange_arena_grid(self, scene_name: str, slot_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Arrange 4 Multi-LIVE Arena sources in a non-overlapping 2x2 grid alongside the right analytics sidebar."""
        grid_boxes = [
            (32, 104, 668, 436),
            (712, 104, 668, 436),
            (32, 552, 668, 436),
            (712, 552, 668, 436),
        ]
        results: list[dict[str, Any]] = []
        for idx, slot in enumerate(slot_entries[:4]):
            x, y, w, h = grid_boxes[idx]
            input_name = slot.get("obs_input_name") or f"LIVE_SRC_{idx + 1}"
            url = slot.get("stream_url") or "about:blank"
            action = await self.upsert_browser_source(
                scene_name=scene_name,
                input_name=input_name,
                url=url,
                width=1280,
                height=720,
                fps=30,
                shutdown=True,
            )
            await self.set_scene_item_transform(scene_name, input_name, x, y, w, h, bounds_type="OBS_BOUNDS_SCALE_INNER")
            results.append({"slot_index": idx + 1, "input_name": input_name, "x": x, "y": y, "w": w, "h": h, "action": action})
        return results

    async def toggle_virtual_cam(self) -> dict[str, Any]:
        await self.call("ToggleVirtualCam")
        return await self.refresh_state()

    async def _emit_state(self) -> None:
        if self.on_state_change:
            await self.on_state_change(self.state.to_dict())
