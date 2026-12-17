"""Replaceable LIVE Event Provider abstraction (Simulation + EulerStream Community + optional TikTools eval)."""
import asyncio
import json
import random
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, Coroutine

import websockets

from ..config import settings
from ..db import utc_now_iso


@dataclass
class NormalizedLiveEvent:
    event_type: str  # comment | gift | like | share | viewer_count | system
    room_handle: str
    sender_name: str
    summary_ar: str
    value: int
    provider: str
    is_simulated: bool
    received_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type,
            "room_handle": self.room_handle,
            "sender_name": self.sender_name,
            "summary_ar": self.summary_ar,
            "value": self.value,
            "provider": self.provider,
            "is_simulated": self.is_simulated,
            "received_at_utc": self.received_at_utc,
        }


class LiveEventProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def start(self, room_handle: str, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        ...

    @abstractmethod
    async def stop(self) -> None:
        ...

    @abstractmethod
    def status(self) -> dict[str, Any]:
        ...


class SimulationEventProvider(LiveEventProvider):
    """Offline/rehearsal provider emitting explicitly tagged [SIMULATED] events."""

    name = "simulation"

    def __init__(self) -> None:
        self._running = False
        self._room = ""
        self._task: asyncio.Task[None] | None = None

    async def start(self, room_handle: str, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        await self.stop()
        self._room = room_handle.strip().lstrip("@") or "demo_arena"
        self._running = True
        self._task = asyncio.create_task(self._loop(emit))

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except BaseException:
                pass
            self._task = None

    async def _loop(self, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        samples = [
            ("comment", "مشاهد_تجريبي", "محاكاة: تفاعل قوي في الدقائق الأخيرة", 1),
            ("gift", "داعم_تجريبي", "محاكاة: إرسال هدية تجريبية (Rose ×5)", 5),
            ("like", "جمهور_تجريبي", "محاكاة: موجة إعجابات (+150)", 150),
            ("viewer_count", "النظام", "محاكاة: عدد المشاهدين الحالي", 1240),
        ]
        try:
            while self._running:
                etype, sender, text, val = random.choice(samples)
                await emit(
                    NormalizedLiveEvent(
                        event_type=etype,
                        room_handle=self._room,
                        sender_name=sender,
                        summary_ar=text,
                        value=val,
                        provider=self.name,
                        is_simulated=True,
                        received_at_utc=utc_now_iso(),
                    )
                )
                await asyncio.sleep(3.5)
        except asyncio.CancelledError:
            raise

    def status(self) -> dict[str, Any]:
        return {
            "provider": self.name,
            "connected": self._running,
            "is_simulated": True,
            "room_handle": self._room,
            "verified": False,
            "last_error": "",
        }


class EulerStreamCommunityProvider(LiveEventProvider):
    """Documented EulerStream Community WebSocket adapter (server-side API key only)."""

    name = "eulerstream_community"

    def __init__(self) -> None:
        self._running = False
        self._connected = False
        self._room = ""
        self._last_error = ""
        self._task: asyncio.Task[None] | None = None

    async def start(self, room_handle: str, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        await self.stop()
        clean_room = room_handle.strip().lstrip("@")
        if not clean_room:
            self._last_error = "Authorized TikTok @handle is required."
            return
        if not settings.eulerstream_api_key:
            self._last_error = "EULERSTREAM_API_KEY is not configured in local .env."
            return
        self._room = clean_room
        self._running = True
        self._last_error = ""
        self._task = asyncio.create_task(self._loop(emit))

    async def stop(self) -> None:
        self._running = False
        self._connected = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except BaseException:
                pass
            self._task = None

    async def _loop(self, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        ws_url = f"wss://ws.eulerstream.com?uniqueId={self._room}&apiKey={settings.eulerstream_api_key}"
        try:
            async with websockets.connect(ws_url, open_timeout=8.0) as ws:
                self._connected = True
                async for raw in ws:
                    if not self._running:
                        break
                    try:
                        data = json.loads(raw)
                        etype = str(data.get("type", "system")).lower()
                        user = data.get("user", {}) or {}
                        sender = str(user.get("nickname") or user.get("uniqueId") or "viewer")
                        summary = str(data.get("comment") or data.get("message") or etype)
                        val = int(data.get("diamondCount") or data.get("likeCount") or data.get("viewerCount") or 1)
                        await emit(
                            NormalizedLiveEvent(
                                event_type=etype,
                                room_handle=self._room,
                                sender_name=sender,
                                summary_ar=summary[:180],
                                value=val,
                                provider=self.name,
                                is_simulated=False,
                                received_at_utc=utc_now_iso(),
                            )
                        )
                    except Exception:
                        continue
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._last_error = f"EulerStream WS error: {exc}"
            self._connected = False
            self._running = False

    def status(self) -> dict[str, Any]:
        return {
            "provider": self.name,
            "connected": self._connected,
            "is_simulated": False,
            "room_handle": self._room,
            "verified": False,
            "last_error": self._last_error,
        }


class TikToolsProvider(LiveEventProvider):
    """Optional TikTools Sandbox/Evaluation adapter (never a permanent production dependency)."""

    name = "tiktools_sandbox"

    def __init__(self) -> None:
        self._last_error = "Evaluation-only adapter: disabled unless TIKTOOLS_API_KEY is supplied."
        self._room = ""

    async def start(self, room_handle: str, emit: Callable[[NormalizedLiveEvent], Coroutine[Any, Any, None]]) -> None:
        self._room = room_handle.strip().lstrip("@")
        if not settings.tiktools_api_key:
            self._last_error = "TIKTOOLS_API_KEY not configured (7-day Sandbox evaluation only)."
            return
        self._last_error = "TikTools Sandbox live WebSocket not verified in Phase 1B.1; keep disabled or test explicitly."

    async def stop(self) -> None:
        return None

    def status(self) -> dict[str, Any]:
        return {
            "provider": self.name,
            "connected": False,
            "is_simulated": False,
            "room_handle": self._room,
            "verified": False,
            "last_error": self._last_error,
        }


class LiveEventManager:
    def __init__(self, on_event: Callable[[dict[str, Any]], Coroutine[Any, Any, None]] | None = None) -> None:
        self._providers: dict[str, LiveEventProvider] = {
            "simulation": SimulationEventProvider(),
            "eulerstream_community": EulerStreamCommunityProvider(),
            "tiktools_sandbox": TikToolsProvider(),
        }
        self._active_name: str = "simulation"
        self._events: deque[dict[str, Any]] = deque(maxlen=250)
        self._on_event = on_event

    async def switch_provider(self, provider_name: str, room_handle: str) -> dict[str, Any]:
        if provider_name not in self._providers:
            raise ValueError(f"Unknown provider: {provider_name}")
        await self._providers[self._active_name].stop()
        self._active_name = provider_name
        await self._providers[provider_name].start(room_handle, self._handle_emit)
        return self.get_status()

    async def stop_all(self) -> dict[str, Any]:
        for p in self._providers.values():
            await p.stop()
        return self.get_status()

    async def _handle_emit(self, ev: NormalizedLiveEvent) -> None:
        item = ev.to_dict()
        self._events.appendleft(item)
        if self._on_event:
            await self._on_event(item)

    def get_events(self, limit: int = 50) -> list[dict[str, Any]]:
        return list(self._events)[:limit]

    def get_status(self) -> dict[str, Any]:
        return {
            "active_provider": self._active_name,
            "details": self._providers[self._active_name].status(),
            "available_providers": list(self._providers.keys()),
        }
