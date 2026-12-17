"""Match Analysis & AI Analyst services operating strictly on actual stored data."""
import json
from typing import Any

import httpx

from ..config import settings
from ..db import get_conn, utc_now_iso
from .rankings import get_latest_snapshot


def list_matches(db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM matches ORDER BY created_at_utc DESC").fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["competitor_ids"] = json.loads(d.pop("competitor_ids_json", "[]"))
            d["scores"] = json.loads(d.pop("scores_json", "{}") or "{}")
            result.append(d)
        return result


def create_match(
    title_ar: str,
    mode: str,
    competitor_ids: list[int],
    status: str = "LIVE",
    db_path: str | None = None,
) -> dict[str, Any]:
    if mode not in ("1V1", "4WAY"):
        raise ValueError("mode must be 1V1 or 4WAY")
    now = utc_now_iso()
    started = now if status == "LIVE" else None
    init_scores = {str(cid): 0 for cid in competitor_ids}
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO matches (title_ar, mode, status, competitor_ids_json, scores_json, timer_seconds, started_at_utc, created_at_utc)
            VALUES (?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (title_ar.strip(), mode, status, json.dumps(competitor_ids), json.dumps(init_scores), started, now),
        )
        mid = cur.lastrowid
        conn.commit()
    return get_match_detail(mid, db_path=db_path)


def update_match_state(
    match_id: int,
    status: str | None = None,
    scores: dict[str, int] | None = None,
    timer_seconds: int | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        m = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        if not m:
            raise ValueError(f"Match {match_id} not found")
        next_status = status if status is not None else m["status"]
        if next_status not in ("UPCOMING", "LIVE", "FINISHED"):
            raise ValueError("Invalid match status")
        next_scores = json.dumps(scores) if scores is not None else (m["scores_json"] or "{}")
        next_timer = int(timer_seconds) if timer_seconds is not None else int(m["timer_seconds"] or 0)
        ended = now if next_status == "FINISHED" else m["ended_at_utc"]
        started = now if (next_status == "LIVE" and not m["started_at_utc"]) else m["started_at_utc"]
        conn.execute(
            """
            UPDATE matches SET status = ?, scores_json = ?, timer_seconds = ?, started_at_utc = ?, ended_at_utc = ?
            WHERE id = ?
            """,
            (next_status, next_scores, next_timer, started, ended, match_id),
        )
        conn.commit()
    return get_match_detail(match_id, db_path=db_path)


def get_match_detail(match_id: int, db_path: str | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        m = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        if not m:
            raise ValueError(f"Match {match_id} not found")
        d = dict(m)
        cids: list[int] = json.loads(d.pop("competitor_ids_json", "[]"))
        notes = [
            dict(n)
            for n in conn.execute(
                "SELECT * FROM match_notes WHERE match_id = ? ORDER BY created_at_utc DESC",
                (match_id,),
            ).fetchall()
        ]

    mena = get_latest_snapshot("MENA_HOURLY", db_path=db_path)
    a1 = get_latest_snapshot("A1_LEAGUE", db_path=db_path)
    mena_map = {e["competitor_id"]: e for e in mena["entries"]}
    a1_map = {e["competitor_id"]: e for e in a1["entries"]}

    with get_conn(db_path) as conn:
        comps = []
        for cid in cids:
            c = conn.execute("SELECT * FROM competitors WHERE id = ?", (cid,)).fetchone()
            if c:
                cd = dict(c)
                cd["mena_latest"] = mena_map.get(cid)
                cd["a1_latest"] = a1_map.get(cid)
                comps.append(cd)

    d["competitor_ids"] = cids
    d["scores"] = json.loads(d.pop("scores_json", "{}") or "{}")
    d["competitors"] = comps
    d["notes"] = notes
    return d


def add_match_note(match_id: int, note_text: str, author: str = "operator", db_path: str | None = None) -> dict[str, Any]:
    if not note_text.strip():
        raise ValueError("Note text cannot be empty.")
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO match_notes (match_id, author, note_text, created_at_utc) VALUES (?, ?, ?, ?)",
            (match_id, author, note_text.strip(), now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM match_notes WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def generate_deterministic_insights(db_path: str | None = None) -> list[dict[str, Any]]:
    """Generate Arabic alerts & commentary strictly from real stored SQLite ranking snapshots."""
    created: list[dict[str, Any]] = []
    now = utc_now_iso()
    for board_type, board_label in (("MENA_HOURLY", "السيرفر العربي (الساعة)"), ("A1_LEAGUE", "دوري A1")):
        data = get_latest_snapshot(board_type, db_path=db_path)
        snap = data["snapshot"]
        if not snap:
            continue
        entries = data["entries"]
        if data["freshness"]["is_stale"]:
            created.append(
                {
                    "severity": "WARNING",
                    "event_type": "DATA_STALE",
                    "headline_ar": f"تنبيه حداثة البيانات: {board_label}",
                    "body_ar": f"آخر رصد مسجل عمره {data['freshness']['age_minutes']} دقيقة. يرجى تحديث الجدول يدوياً.",
                    "commentary_ar": "ننوه للمشاهدين أن جدول الترتيب بانتظار التحديث الساعي الجديد.",
                    "source_origin": snap["source_type"],
                    "evidence_ref": f"snapshot:{snap['id']}",
                    "created_at_utc": now,
                }
            )

        for e in entries:
            delta = e.get("rank_delta")
            if delta is not None and delta >= 2:
                created.append(
                    {
                        "severity": "HIGHLIGHT",
                        "event_type": "RANK_SURGE",
                        "headline_ar": f"تقدم لافت: {e['display_name_ar']} (+{delta} مراكز)",
                        "body_ar": f"تقدم {e['display_name_ar']} إلى المركز #{e['rank']} في {board_label} برصيد {e['score']:,} نقطة.",
                        "commentary_ar": f"قراءة سريعة: {e['display_name_ar']} يقفز {delta} مراكز دفعة واحدة نحو المركز #{e['rank']}!",
                        "source_origin": snap["source_type"],
                        "evidence_ref": f"snapshot:{snap['id']}#rank:{e['rank']}",
                        "created_at_utc": now,
                    }
                )
            elif delta is not None and delta <= -2:
                created.append(
                    {
                        "severity": "INFO",
                        "event_type": "RANK_DROP",
                        "headline_ar": f"تراجع في الترتيب: {e['display_name_ar']} ({delta} مراكز)",
                        "body_ar": f"تراجع {e['display_name_ar']} إلى المركز #{e['rank']} في {board_label}.",
                        "commentary_ar": f"تحديث الترتيب: {e['display_name_ar']} يتراجع إلى المركز #{e['rank']}.",
                        "source_origin": snap["source_type"],
                        "evidence_ref": f"snapshot:{snap['id']}#rank:{e['rank']}",
                        "created_at_utc": now,
                    }
                )

        if len(entries) >= 2:
            gap = entries[0]["score"] - entries[1]["score"]
            if 0 <= gap <= 5000:
                created.append(
                    {
                        "severity": "INFO",
                        "event_type": "CLOSE_GAP",
                        "headline_ar": f"صراع الصدارة متقارب في {board_label}",
                        "body_ar": f"الفارق بين #{entries[0]['rank']} ({entries[0]['display_name_ar']}) و#{entries[1]['rank']} ({entries[1]['display_name_ar']}) هو {gap:,} نقطة فقط.",
                        "commentary_ar": f"منافسة مشتعلة على المركز الأول في {board_label} بفارق {gap:,} نقطة فقط.",
                        "source_origin": snap["source_type"],
                        "evidence_ref": f"snapshot:{snap['id']}#gap:{gap}",
                        "created_at_utc": now,
                    }
                )

    with get_conn(db_path) as conn:
        saved = []
        for item in created:
            cur = conn.execute(
                """
                INSERT INTO analyst_alerts (severity, event_type, headline_ar, body_ar, commentary_ar, source_origin, evidence_ref, created_at_utc, acknowledged)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    item["severity"],
                    item["event_type"],
                    item["headline_ar"],
                    item["body_ar"],
                    item["commentary_ar"],
                    item["source_origin"],
                    item["evidence_ref"],
                    item["created_at_utc"],
                ),
            )
            row = conn.execute("SELECT * FROM analyst_alerts WHERE id = ?", (cur.lastrowid,)).fetchone()
            saved.append(dict(row))
        conn.commit()
        return saved


def acknowledge_alert(alert_id: int, db_path: str | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        conn.execute("UPDATE analyst_alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))
        conn.commit()
        row = conn.execute("SELECT * FROM analyst_alerts WHERE id = ?", (alert_id,)).fetchone()
        if not row:
            raise ValueError(f"Alert {alert_id} not found")
        return dict(row)


def list_alerts(limit: int = 30, db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM analyst_alerts ORDER BY created_at_utc DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


async def optional_ollama_summary(db_path: str | None = None) -> dict[str, Any]:
    """Optional local Ollama summary strictly grounded in stored SQLite snapshots."""
    if not settings.ollama_enabled:
        return {"enabled": False, "summary_ar": "", "message": "Ollama disabled in local config."}

    mena = get_latest_snapshot("MENA_HOURLY", db_path=db_path)
    a1 = get_latest_snapshot("A1_LEAGUE", db_path=db_path)
    if not mena["entries"] and not a1["entries"]:
        return {"enabled": True, "summary_ar": "", "message": "No stored ranking data available to summarize."}

    prompt = (
        "أنت محلل بث رياضي محترف باللغة العربية. لخّص الترتيب التالي في جملتين دقيقتين فقط دون اختلاق أي أرقام:\n"
        f"MENA: {json.dumps(mena['entries'][:5], ensure_ascii=False)}\n"
        f"A1: {json.dumps(a1['entries'][:5], ensure_ascii=False)}"
    )
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                f"{settings.ollama_url.rstrip('/')}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
            )
            resp.raise_for_status()
            data = resp.json()
            return {"enabled": True, "summary_ar": data.get("response", "").strip(), "message": "OK"}
    except Exception as exc:
        return {"enabled": True, "summary_ar": "", "message": f"Ollama unavailable: {exc}"}
