"""TokTik HQ Developer API v1 integration service (rankings, live-check, playback)."""
from datetime import datetime, timezone
from typing import Any

import httpx

from ..config import settings
from ..db import utc_now_iso
from .rankings import publish_snapshot, upsert_competitor

BOARD_MAP = {
    "MENA_HOURLY": "hourly",
    "A1_LEAGUE": "league_a1",
}


class ToktikHQError(Exception):
    """Raised when TokTik HQ API configuration or request fails."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _require_headers() -> dict[str, str]:
    key = settings.toktikhq_api_key.strip()
    if not key:
        raise ToktikHQError(
            "مفتاح TokTik HQ API غير مضبوط. أضفه من زر الإعدادات أو في ملف .env (TOKTIKHQ_API_KEY).",
            status_code=400,
        )
    return {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "STUDIO-AL-SHAYEB/1.0",
    }


def _extract_error_detail(resp: httpx.Response) -> str:
    try:
        payload = resp.json()
        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict):
                return str(err.get("message") or err.get("code") or resp.text)
            return str(payload.get("message") or payload.get("detail") or resp.text)
    except Exception:
        pass
    return resp.text[:300] or f"HTTP {resp.status_code}"


async def _request(method: str, path: str, **kwargs: Any) -> tuple[int, dict[str, Any]]:
    headers = _require_headers()
    base = settings.toktikhq_base_url.rstrip("/")
    url = f"{base}{path}"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.request(method, url, headers=headers, **kwargs)
    except httpx.RequestError as exc:
        raise ToktikHQError(f"تعذر الاتصال بـ TokTik HQ API: {exc}", status_code=502) from exc

    if resp.status_code == 401:
        raise ToktikHQError("مفتاح TokTik HQ API غير صالح أو منتهي الصلاحية (401).", status_code=401)
    if resp.status_code == 403:
        detail = _extract_error_detail(resp)
        raise ToktikHQError(f"صلاحيات مفتاح TokTik HQ غير كافية (403): {detail}", status_code=403)
    if resp.status_code == 429:
        detail = _extract_error_detail(resp)
        raise ToktikHQError(f"تم تجاوز حد الطلبات في TokTik HQ (429): {detail}", status_code=429)
    if resp.status_code >= 400:
        detail = _extract_error_detail(resp)
        raise ToktikHQError(f"خطأ من TokTik HQ ({resp.status_code}): {detail}", status_code=resp.status_code)

    try:
        data = resp.json()
    except Exception as exc:
        raise ToktikHQError("استجابة غير صالحة (ليست JSON) من TokTik HQ.", status_code=502) from exc
    return resp.status_code, data


def _to_slot_hour(observed_iso: str) -> str:
    try:
        dt = datetime.fromisoformat(observed_iso.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        dt = datetime.now(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:00:00Z")


async def sync_official_rankings(
    board_type: str = "MENA_HOURLY",
    region: str = "MENA",
    limit: int = 50,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Fetch official ranking board from TokTik HQ and publish a local verified snapshot."""
    if board_type not in BOARD_MAP:
        raise ToktikHQError("نوع اللوحة غير مدعوم. اختر MENA_HOURLY أو A1_LEAGUE.", status_code=400)

    board_key = BOARD_MAP[board_type]
    safe_limit = max(1, min(int(limit), 100))
    _, payload = await _request(
        "GET",
        "/rankings/official",
        params={"board": board_key, "region": region.strip().upper() or "MENA", "limit": safe_limit},
    )

    board = (payload.get("data") or {}).get("board") or {}
    provenance = payload.get("provenance") or {}
    raw_entries = board.get("entries") or []
    if not raw_entries:
        coverage_status = provenance.get("coverageStatus", "unknown")
        raise ToktikHQError(
            f"لا توجد بيانات متاحة حالياً من TokTik HQ للوحة {board_key} ({region}) — الحالة: {coverage_status}.",
            status_code=404,
        )

    observed_at = str(provenance.get("observedAt") or utc_now_iso())
    slot_hour = _to_slot_hour(observed_at)

    entries_payload: list[dict[str, Any]] = []
    seen_cids: set[int] = set()
    seen_ranks: set[int] = set()
    masked_count = 0

    for idx, item in enumerate(raw_entries, start=1):
        rank = int(item.get("rank") or idx)
        if rank < 1 or rank in seen_ranks:
            continue

        is_masked = bool(item.get("masked"))
        if is_masked:
            masked_count += 1

        raw_handle = (item.get("uniqueId") or "").strip().lstrip("@")
        creator_uid = str(item.get("creatorUid") or "").strip()
        if not raw_handle or "•" in raw_handle or "*" in raw_handle:
            handle = creator_uid if creator_uid else f"masked_{board_key}_r{rank}"
        else:
            handle = raw_handle

        nickname = (item.get("nickname") or "").strip()
        if not nickname or "•" in nickname:
            display_name = f"متسابق #{rank}" if is_masked else handle
        else:
            display_name = nickname

        league_tier = (item.get("leagueClass") or ("A1" if board_type == "A1_LEAGUE" else "MENA")).strip().upper()
        score = max(0, int(item.get("score") or 0))
        is_live = bool(item.get("isLive"))

        comp = upsert_competitor(
            handle=handle,
            display_name_ar=display_name,
            league_tier=league_tier,
            region=region.strip().upper() or "MENA",
            is_authorized_source=not is_masked,
            notes="TokTik HQ API",
            db_path=db_path,
        )
        cid = int(comp["id"])
        if cid in seen_cids:
            continue

        seen_cids.add(cid)
        seen_ranks.add(rank)
        entries_payload.append(
            {
                "competitor_id": cid,
                "rank": rank,
                "score": score,
                "entry_note": "LIVE" if is_live else "",
            }
        )

    if not entries_payload:
        raise ToktikHQError("تعذر استخراج صفوف صالحة من استجابة TokTik HQ.", status_code=422)

    snapshot = publish_snapshot(
        board_type=board_type,
        slot_hour_utc=slot_hour,
        observed_at_utc=observed_at,
        entries=entries_payload,
        source_type="API_VERIFIED",
        verification_status="TOKTIKHQ_API",
        entered_by="toktikhq_api",
        notes=f"TokTik HQ ({board_key}/{region}) — masked: {masked_count}",
        correction_reason="تحديث تلقائي من TokTik HQ API",
        db_path=db_path,
    )
    snapshot["toktikhq_meta"] = {
        "board": board_key,
        "region": region,
        "coverage_status": provenance.get("coverageStatus"),
        "freshness": provenance.get("freshness"),
        "masked_count": masked_count,
        "total_synced": len(entries_payload),
    }
    return snapshot


async def check_live_status(handles: list[str]) -> dict[str, Any]:
    """Check real-time TikTok LIVE status for up to 200 handles via TokTik HQ watchlist/live-check."""
    cleaned = [h.strip().lstrip("@") for h in handles if h and h.strip()]
    if not cleaned:
        raise ToktikHQError("أدخل اسماً واحداً على الأقل لفحص البث المباشر.", status_code=400)
    if len(cleaned) > 200:
        cleaned = cleaned[:200]

    _, payload = await _request(
        "POST",
        "/watchlist/live-check",
        json={"handles": cleaned},
    )
    return payload


async def fetch_creator_playback(uid_or_handle: str) -> dict[str, Any]:
    """Resolve creatorUid (if handle given) and fetch HLS/FLV playback URLs from TokTik HQ."""
    target = uid_or_handle.strip().lstrip("@")
    if not target:
        raise ToktikHQError("اسم الستريمر أو المعرف مطلوب.", status_code=400)

    uid = target
    resolved_handle = target
    if not target.isdigit():
        _, batch = await _request("POST", "/creators/batch", json={"handles": [target]})
        items = batch.get("items") or batch.get("results") or batch.get("data") or []
        found_uid = ""
        if isinstance(items, list) and items:
            first = items[0]
            if isinstance(first, dict) and first.get("creatorUid"):
                found_uid = str(first["creatorUid"])
                resolved_handle = str(first.get("handle") or target)
        if not found_uid:
            # Fallback to live-check to discover creatorUid / roomId
            lc = await check_live_status([target])
            res_list = lc.get("results") or []
            if res_list and res_list[0].get("creatorUid"):
                found_uid = str(res_list[0]["creatorUid"])
        if not found_uid:
            raise ToktikHQError(f"لم يتم العثور على creatorUid للحساب @{target} في TokTik HQ.", status_code=404)
        uid = found_uid

    status_code, playback = await _request("GET", f"/live/creators/{uid}/playback")
    if status_code == 202:
        return {
            "status": "resolving",
            "creator_uid": uid,
            "handle": resolved_handle,
            "message": "جاري تجهيز رابط البث، أعد المحاولة بعد ثوانٍ.",
            "raw": playback,
        }
    return {
        "status": playback.get("status", "unknown"),
        "creator_uid": uid,
        "handle": resolved_handle,
        "room_id": playback.get("roomId"),
        "title": playback.get("title"),
        "nickname": playback.get("nickname"),
        "hls_url": playback.get("hlsUrl"),
        "flv_url": playback.get("flvUrl"),
        "expires_at": playback.get("expiresAt"),
        "source": playback.get("source"),
        "message": playback.get("message"),
    }
