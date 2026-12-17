"""WebSocket broadcast hub for Studio UI (/ws/studio) and OBS Overlays (/ws/overlays)."""
import asyncio
import json
from typing import Any
from fastapi import WebSocket


class WsHub:
    def __init__(self) -> None:
        self._studio_clients: set[WebSocket] = set()
        self._overlay_clients: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect_studio(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._studio_clients.add(ws)

    async def disconnect_studio(self, ws: WebSocket) -> None:
        async with self._lock:
            self._studio_clients.discard(ws)

    async def connect_overlay(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._overlay_clients.add(ws)

    async def disconnect_overlay(self, ws: WebSocket) -> None:
        async with self._lock:
            self._overlay_clients.discard(ws)

    async def broadcast_studio(self, event_type: str, payload: Any) -> None:
        msg = json.dumps({"type": event_type, "payload": payload}, ensure_ascii=False)
        await self._send_many(self._studio_clients, msg, is_overlay=False)

    async def broadcast_overlay(self, event_type: str, payload: Any) -> None:
        msg = json.dumps({"type": event_type, "payload": payload}, ensure_ascii=False)
        await self._send_many(self._overlay_clients, msg, is_overlay=True)

    async def _send_many(self, clients: set[WebSocket], msg: str, is_overlay: bool) -> None:
        async with self._lock:
            targets = list(clients)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await asyncio.wait_for(ws.send_text(msg), timeout=1.5)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                target_set = self._overlay_clients if is_overlay else self._studio_clients
                for ws in dead:
                    target_set.discard(ws)


ws_hub = WsHub()
