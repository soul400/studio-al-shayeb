"""Multi-LIVE Arena service & replaceable VideoSourceProvider abstraction."""
from abc import ABC, abstractmethod
from typing import Any

from ..db import get_conn, utc_now_iso


class VideoSourceProvider(ABC):
    """Replaceable video acquisition contract for Multi-LIVE Arena slots."""

    mode_key: str

    @abstractmethod
    async def activate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        """Returns (status, error_message)."""
        ...

    @abstractmethod
    async def deactivate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        ...


class BrowserSourceProvider(VideoSourceProvider):
    mode_key = "browser_source"

    async def activate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        if not slot["handle"] or not slot["is_authorized"]:
            return "FALLBACK", "يتطلب حساباً مصرحاً به قبل التفعيل."
        if not obs_client.state.connected:
            return "OFFLINE", "تم الحفظ محلياً — OBS غير متصل لتشغيل Browser Source."
        try:
            await obs_client.call(
                "SetInputSettings",
                {
                    "inputName": slot["obs_input_name"],
                    "inputSettings": {"url": slot["stream_url"], "fps": 30, "shutdown": True},
                    "overlay": True,
                },
            )
            try:
                await obs_client.refresh_browser_input(slot["obs_input_name"])
            except Exception:
                pass
            return "CONNECTED", ""
        except Exception as exc:
            return "FALLBACK", f"تعذر تحديث مصدر OBS ({slot['obs_input_name']}): {exc}"

    async def deactivate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        if obs_client.state.connected and slot["obs_input_name"]:
            try:
                await obs_client.call(
                    "SetInputSettings",
                    {
                        "inputName": slot["obs_input_name"],
                        "inputSettings": {"url": "about:blank", "shutdown": True},
                        "overlay": True,
                    },
                )
            except Exception:
                pass
        return "OFFLINE", ""


class WindowCaptureProvider(VideoSourceProvider):
    mode_key = "window_capture"

    async def activate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        if not slot["handle"] or not slot["is_authorized"]:
            return "FALLBACK", "يتطلب حساباً مصرحاً به."
        if not obs_client.state.connected:
            return "OFFLINE", "جاهز محلياً (Window + WASAPI) — OBS غير متصل."
        return "CONNECTED", ""

    async def deactivate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        return "OFFLINE", ""


class FallbackSlateProvider(VideoSourceProvider):
    mode_key = "fallback_slate"

    async def activate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        return "FALLBACK", "وضع الشريحة البديلة (بدون فك تشفير فيديو)"

    async def deactivate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        return "OFFLINE", ""


class SimulatedVideoProvider(VideoSourceProvider):
    mode_key = "simulated"

    async def activate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        return "SIMULATED", "مصدر محاكاة للاختبار المحلي فقط (ليس بث TikTok حقيقي)"

    async def deactivate(self, slot: dict[str, Any], obs_client: Any) -> tuple[str, str]:
        return "OFFLINE", ""


VIDEO_PROVIDERS: dict[str, VideoSourceProvider] = {
    "browser_source": BrowserSourceProvider(),
    "window_capture": WindowCaptureProvider(),
    "fallback_slate": FallbackSlateProvider(),
    "simulated": SimulatedVideoProvider(),
}


def list_arena_slots(db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM arena_slots ORDER BY slot_index ASC").fetchall()
        return [dict(r) for r in rows]


def update_arena_slot(
    slot_index: int,
    handle: str,
    display_name_ar: str,
    source_mode: str,
    obs_input_name: str,
    stream_url: str,
    is_authorized: bool,
    db_path: str | None = None,
) -> dict[str, Any]:
    if slot_index not in (1, 2, 3, 4):
        raise ValueError("slot_index must be 1..4")
    if source_mode not in VIDEO_PROVIDERS:
        raise ValueError(f"Unsupported source_mode: {source_mode}")
    clean_handle = handle.strip().lstrip("@")
    url = stream_url.strip() or (f"https://www.tiktok.com/@{clean_handle}/live" if clean_handle else "")
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE arena_slots
            SET handle = ?, display_name_ar = ?, source_mode = ?, obs_input_name = ?,
                stream_url = ?, is_authorized = ?, updated_at_utc = ?
            WHERE slot_index = ?
            """,
            (
                clean_handle,
                display_name_ar.strip() or (f"@{clean_handle}" if clean_handle else f"المصدر {slot_index}"),
                source_mode,
                obs_input_name.strip() or f"LIVE_SRC_{slot_index}",
                url,
                int(is_authorized),
                now,
                slot_index,
            ),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())


def clear_arena_slot(slot_index: int, db_path: str | None = None) -> dict[str, Any]:
    if slot_index not in (1, 2, 3, 4):
        raise ValueError("slot_index must be 1..4")
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE arena_slots
            SET handle = '', display_name_ar = ?, source_mode = 'browser_source',
                stream_url = '', is_authorized = 0, is_active = 0, muted = 1,
                status = 'OFFLINE', last_error = '', updated_at_utc = ?
            WHERE slot_index = ?
            """,
            (f"المصدر {slot_index}", now, slot_index),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())


def reorder_arena_slots(source_index: int, target_index: int, db_path: str | None = None) -> list[dict[str, Any]]:
    if source_index not in (1, 2, 3, 4) or target_index not in (1, 2, 3, 4):
        raise ValueError("Slot indices must be 1..4")
    if source_index == target_index:
        return list_arena_slots(db_path)
    fields = ("handle", "display_name_ar", "source_mode", "obs_input_name", "stream_url", "is_authorized", "is_active", "muted", "volume_db", "status", "last_error")
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        a = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (source_index,)).fetchone())
        b = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (target_index,)).fetchone())
        set_clause = ", ".join(f"{f} = ?" for f in fields) + ", updated_at_utc = ?"
        conn.execute(f"UPDATE arena_slots SET {set_clause} WHERE slot_index = ?", (*[b[f] for f in fields], now, source_index))
        conn.execute(f"UPDATE arena_slots SET {set_clause} WHERE slot_index = ?", (*[a[f] for f in fields], now, target_index))
        conn.commit()
    return list_arena_slots(db_path)


async def set_slot_active(slot_index: int, active: bool, obs_client: Any, db_path: str | None = None) -> dict[str, Any]:
    if slot_index not in (1, 2, 3, 4):
        raise ValueError("slot_index must be 1..4")
    with get_conn(db_path) as conn:
        slot = dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())
    provider = VIDEO_PROVIDERS.get(slot["source_mode"], VIDEO_PROVIDERS["fallback_slate"])
    if active:
        status, err = await provider.activate(slot, obs_client)
    else:
        status, err = await provider.deactivate(slot, obs_client)
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE arena_slots SET is_active = ?, status = ?, last_error = ?, updated_at_utc = ? WHERE slot_index = ?",
            (int(active), status, err, now, slot_index),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM arena_slots WHERE slot_index = ?", (slot_index,)).fetchone())
