"""Ranking Center: Competitor registry, manual MENA Hourly & A1 League snapshots, deltas, and audit trail."""
import json
from datetime import datetime, timezone
from typing import Any

from ..db import get_conn, utc_now_iso

FRESHNESS_MAX_AGE_MINUTES = {
    "MENA_HOURLY": 65,
    "A1_LEAGUE": 24 * 60,
}


def normalize_handle(handle: str) -> str:
    clean = handle.strip().lstrip("@").lower()
    if not clean:
        raise ValueError("Competitor handle cannot be empty.")
    return clean


def compute_freshness(board_type: str, observed_at_utc: str, source_type: str) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    obs_dt = datetime.fromisoformat(observed_at_utc.replace("Z", "+00:00"))
    age_minutes = max(0, int((now - obs_dt).total_seconds() // 60))
    max_age = FRESHNESS_MAX_AGE_MINUTES.get(board_type, 65)
    is_stale = age_minutes > max_age
    if is_stale:
        badge = "STALE"
        label_ar = "بيانات قديمة"
    elif source_type == "API_VERIFIED":
        badge = "API_VERIFIED"
        label_ar = "بيانات موثقة"
    else:
        badge = "MANUAL"
        label_ar = "إدخال يدوي"
    return {
        "freshness_status": badge,
        "freshness_label_ar": label_ar,
        "age_minutes": age_minutes,
        "is_stale": is_stale,
    }


def list_competitors(db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM competitors ORDER BY league_tier ASC, display_name_ar ASC"
        ).fetchall()
        return [dict(r) for r in rows]


def upsert_competitor(
    handle: str,
    display_name_ar: str,
    league_tier: str = "A1",
    region: str = "MENA",
    is_authorized_source: bool = False,
    notes: str = "",
    db_path: str | None = None,
) -> dict[str, Any]:
    norm = normalize_handle(handle)
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        existing = conn.execute("SELECT id FROM competitors WHERE handle = ?", (norm,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE competitors
                SET display_name_ar = ?, league_tier = ?, region = ?, is_authorized_source = ?, notes = ?, updated_at_utc = ?
                WHERE id = ?
                """,
                (display_name_ar.strip(), league_tier.strip().upper(), region.strip().upper(), int(is_authorized_source), notes.strip(), now, existing["id"]),
            )
            cid = existing["id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO competitors (handle, display_name_ar, league_tier, region, is_authorized_source, notes, created_at_utc, updated_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (norm, display_name_ar.strip(), league_tier.strip().upper(), region.strip().upper(), int(is_authorized_source), notes.strip(), now, now),
            )
            cid = cur.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM competitors WHERE id = ?", (cid,)).fetchone()
        return dict(row)


def publish_snapshot(
    board_type: str,
    slot_hour_utc: str,
    observed_at_utc: str,
    entries: list[dict[str, Any]],
    source_type: str = "MANUAL",
    verification_status: str = "MANUAL_VERIFIED",
    entered_by: str = "operator",
    notes: str = "",
    correction_reason: str = "",
    db_path: str | None = None,
) -> dict[str, Any]:
    if board_type not in ("MENA_HOURLY", "A1_LEAGUE"):
        raise ValueError("Invalid board_type. Must be MENA_HOURLY or A1_LEAGUE.")
    if not entries:
        raise ValueError("Snapshot must contain at least one ranking entry.")

    seen_ranks: set[int] = set()
    seen_competitors: set[int] = set()
    for item in entries:
        rank = int(item["rank"])
        cid = int(item["competitor_id"])
        score = int(item["score"])
        if rank < 1:
            raise ValueError(f"Invalid rank {rank}: must be >= 1.")
        if score < 0:
            raise ValueError(f"Invalid score {score}: must be >= 0.")
        if rank in seen_ranks:
            raise ValueError(f"Duplicate rank #{rank} in snapshot.")
        if cid in seen_competitors:
            raise ValueError(f"Duplicate competitor_id {cid} in snapshot.")
        seen_ranks.add(rank)
        seen_competitors.add(cid)

    entered_at = utc_now_iso()
    with get_conn(db_path) as conn:
        # Check if slot_hour already exists for this board
        existing_slot = conn.execute(
            """
            SELECT id, revision FROM ranking_snapshots
            WHERE board_type = ? AND slot_hour_utc = ? AND is_current = 1
            ORDER BY revision DESC LIMIT 1
            """,
            (board_type, slot_hour_utc),
        ).fetchone()

        if existing_slot and not correction_reason.strip():
            raise ValueError(
                f"Snapshot for {board_type} at {slot_hour_utc} already exists. Provide correction_reason to publish a revision."
            )

        # Previous active snapshot for delta calculation (excluding the exact slot being corrected)
        prev_snap = conn.execute(
            """
            SELECT id FROM ranking_snapshots
            WHERE board_type = ? AND is_current = 1 AND slot_hour_utc < ?
            ORDER BY slot_hour_utc DESC, revision DESC LIMIT 1
            """,
            (board_type, slot_hour_utc),
        ).fetchone()

        prev_map: dict[int, tuple[int, int]] = {}
        if prev_snap:
            for r in conn.execute(
                "SELECT competitor_id, rank, score FROM ranking_entries WHERE snapshot_id = ?",
                (prev_snap["id"],),
            ).fetchall():
                prev_map[r["competitor_id"]] = (r["rank"], r["score"])

        revision = (existing_slot["revision"] + 1) if existing_slot else 1
        if existing_slot:
            conn.execute("UPDATE ranking_snapshots SET is_current = 0 WHERE id = ?", (existing_slot["id"],))

        cur = conn.execute(
            """
            INSERT INTO ranking_snapshots (
                board_type, slot_hour_utc, observed_at_utc, entered_at_utc,
                source_type, verification_status, revision, is_current, entered_by, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                board_type,
                slot_hour_utc,
                observed_at_utc,
                entered_at,
                source_type,
                verification_status,
                revision,
                entered_by,
                notes.strip(),
            ),
        )
        snapshot_id = cur.lastrowid

        sorted_entries = sorted(entries, key=lambda x: int(x["rank"]))
        for item in sorted_entries:
            cid = int(item["competitor_id"])
            rank = int(item["rank"])
            score = int(item["score"])
            prev_rank = prev_map[cid][0] if cid in prev_map else None
            rank_delta = (prev_rank - rank) if prev_rank is not None else None
            score_delta = (score - prev_map[cid][1]) if cid in prev_map else None
            conn.execute(
                """
                INSERT INTO ranking_entries (
                    snapshot_id, competitor_id, rank, score, prev_rank, rank_delta, score_delta, entry_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (snapshot_id, cid, rank, score, prev_rank, rank_delta, score_delta, str(item.get("entry_note", "")).strip()),
            )

        action = "CORRECTION_REVISION" if existing_slot else "PUBLISH_SNAPSHOT"
        conn.execute(
            """
            INSERT INTO ranking_audit_log (snapshot_id, action, reason, diff_json, actor, created_at_utc)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                action,
                correction_reason.strip() or "Initial hourly/league publication",
                json.dumps({"board_type": board_type, "slot_hour_utc": slot_hour_utc, "revision": revision, "count": len(sorted_entries)}),
                entered_by,
                entered_at,
            ),
        )
        conn.commit()
    return get_latest_snapshot(board_type, db_path=db_path)


def get_latest_snapshot(board_type: str, db_path: str | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        snap = conn.execute(
            """
            SELECT * FROM ranking_snapshots
            WHERE board_type = ? AND is_current = 1
            ORDER BY slot_hour_utc DESC, revision DESC LIMIT 1
            """,
            (board_type,),
        ).fetchone()
        if not snap:
            return {
                "board_type": board_type,
                "snapshot": None,
                "entries": [],
                "freshness": {
                    "freshness_status": "OFFLINE",
                    "freshness_label_ar": "لا توجد بيانات",
                    "age_minutes": None,
                    "is_stale": True,
                },
            }
        entries = conn.execute(
            """
            SELECT re.*, c.handle, c.display_name_ar, c.league_tier, c.region
            FROM ranking_entries re
            JOIN competitors c ON c.id = re.competitor_id
            WHERE re.snapshot_id = ?
            ORDER BY re.rank ASC
            """,
            (snap["id"],),
        ).fetchall()
        snap_dict = dict(snap)
        freshness = compute_freshness(board_type, snap_dict["observed_at_utc"], snap_dict["source_type"])
        return {
            "board_type": board_type,
            "snapshot": snap_dict,
            "entries": [dict(e) for e in entries],
            "freshness": freshness,
        }


def list_snapshot_history(board_type: str, limit: int = 24, db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT rs.*, COUNT(re.id) AS entry_count
            FROM ranking_snapshots rs
            LEFT JOIN ranking_entries re ON re.snapshot_id = rs.id
            WHERE rs.board_type = ?
            GROUP BY rs.id
            ORDER BY rs.slot_hour_utc DESC, rs.revision DESC
            LIMIT ?
            """,
            (board_type, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def list_audit_log(limit: int = 30, db_path: str | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT ral.*, rs.board_type, rs.slot_hour_utc, rs.revision
            FROM ranking_audit_log ral
            JOIN ranking_snapshots rs ON rs.id = ral.snapshot_id
            ORDER BY ral.created_at_utc DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_snapshot_by_id(snapshot_id: int, db_path: str | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        snap = conn.execute("SELECT * FROM ranking_snapshots WHERE id = ?", (snapshot_id,)).fetchone()
        if not snap:
            raise ValueError(f"Snapshot {snapshot_id} not found")
        entries = conn.execute(
            """
            SELECT re.*, c.handle, c.display_name_ar, c.league_tier, c.region
            FROM ranking_entries re
            JOIN competitors c ON c.id = re.competitor_id
            WHERE re.snapshot_id = ?
            ORDER BY re.rank ASC
            """,
            (snapshot_id,),
        ).fetchall()
        snap_dict = dict(snap)
        return {
            "board_type": snap_dict["board_type"],
            "snapshot": snap_dict,
            "entries": [dict(e) for e in entries],
            "freshness": compute_freshness(snap_dict["board_type"], snap_dict["observed_at_utc"], snap_dict["source_type"]),
        }


def delete_competitor(competitor_id: int, db_path: str | None = None) -> None:
    with get_conn(db_path) as conn:
        used = conn.execute("SELECT COUNT(*) FROM ranking_entries WHERE competitor_id = ?", (competitor_id,)).fetchone()[0]
        if used > 0:
            raise ValueError("لا يمكن حذف متسابق مرتبط بلقطات تصنيف تاريخية.")
        conn.execute("DELETE FROM competitors WHERE id = ?", (competitor_id,))
        conn.commit()


def parse_bulk_entries(raw_text: str, default_tier: str = "A1", db_path: str | None = None) -> list[dict[str, Any]]:
    """Parse bulk lines like '1, @alshayeb, 145000' or '1 | الشايب | 145000' and auto-register missing competitors."""
    parsed: list[dict[str, Any]] = []
    for line in raw_text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        sep = "," if "," in clean else ("|" if "|" in clean else ("\t" if "\t" in clean else None))
        parts = [p.strip() for p in (clean.split(sep) if sep else clean.split())]
        if len(parts) < 3:
            raise ValueError(f"سطر غير صالح: '{clean}' — الصيغة المطلوبة: الترتيب, @الحساب, النقاط")
        rank = int(parts[0].lstrip("#"))
        handle = normalize_handle(parts[1])
        score = int(parts[2].replace(",", ""))
        display_name = parts[3] if len(parts) >= 4 and parts[3] else f"@{handle}"
        comp = upsert_competitor(handle=handle, display_name_ar=display_name, league_tier=default_tier, db_path=db_path)
        parsed.append({"competitor_id": comp["id"], "rank": rank, "score": score})
    return parsed
