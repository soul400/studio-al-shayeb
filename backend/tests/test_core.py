"""Unit and integration tests for STUDIO AL-SHAYEB backend."""
import asyncio
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings, validate_local_bind_host
from app.db import init_db
from app.main import app
from app.secret_store import is_protected_secret, protect_secret, unprotect_secret
from app.services.live_events import LiveEventManager
from app.services.matches import add_match_note, create_match, generate_deterministic_insights, get_match_detail
from app.services.rankings import (
    compute_freshness,
    get_latest_snapshot,
    list_audit_log,
    publish_snapshot,
    upsert_competitor,
)


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    db_file = str(tmp_path / "test_studio.db")
    monkeypatch.setattr(settings, "db_path", db_file)
    init_db(db_file)
    return db_file


def test_sqlite_wal_enabled(temp_db: str) -> None:
    with sqlite3.connect(temp_db) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert mode.lower() == "wal"


def test_ranking_publish_deltas_and_audit(temp_db: str) -> None:
    c1 = upsert_competitor("@Alpha_King", "ألفا كينج", "A1", "MENA", True, db_path=temp_db)
    c2 = upsert_competitor("@Beta_Star", "بيتا ستار", "A1", "MENA", True, db_path=temp_db)

    h1 = "2026-12-08T10:00:00Z"
    h2 = "2026-12-08T11:00:00Z"

    publish_snapshot(
        board_type="MENA_HOURLY",
        slot_hour_utc=h1,
        observed_at_utc=h1,
        entries=[
            {"competitor_id": c1["id"], "rank": 1, "score": 10000},
            {"competitor_id": c2["id"], "rank": 2, "score": 8000},
        ],
        db_path=temp_db,
    )

    # Duplicate rank must fail
    with pytest.raises(ValueError, match="Duplicate rank"):
        publish_snapshot(
            board_type="MENA_HOURLY",
            slot_hour_utc=h2,
            observed_at_utc=h2,
            entries=[
                {"competitor_id": c1["id"], "rank": 1, "score": 12000},
                {"competitor_id": c2["id"], "rank": 1, "score": 13000},
            ],
            db_path=temp_db,
        )

    # Swap ranks in hour 2
    res = publish_snapshot(
        board_type="MENA_HOURLY",
        slot_hour_utc=h2,
        observed_at_utc=h2,
        entries=[
            {"competitor_id": c2["id"], "rank": 1, "score": 15000},
            {"competitor_id": c1["id"], "rank": 2, "score": 12000},
        ],
        db_path=temp_db,
    )
    assert res["entries"][0]["handle"] == "beta_star"
    assert res["entries"][0]["rank_delta"] == 1  # moved from 2 to 1
    assert res["entries"][1]["rank_delta"] == -1  # moved from 1 to 2

    # Correction revision requires reason
    with pytest.raises(ValueError, match="correction_reason"):
        publish_snapshot(
            board_type="MENA_HOURLY",
            slot_hour_utc=h2,
            observed_at_utc=h2,
            entries=[
                {"competitor_id": c2["id"], "rank": 1, "score": 15500},
                {"competitor_id": c1["id"], "rank": 2, "score": 12000},
            ],
            db_path=temp_db,
        )

    publish_snapshot(
        board_type="MENA_HOURLY",
        slot_hour_utc=h2,
        observed_at_utc=h2,
        entries=[
            {"competitor_id": c2["id"], "rank": 1, "score": 15500},
            {"competitor_id": c1["id"], "rank": 2, "score": 12000},
        ],
        correction_reason="تصحيح رصيد المركز الأول",
        db_path=temp_db,
    )
    audits = list_audit_log(db_path=temp_db)
    assert audits[0]["action"] == "CORRECTION_REVISION"


def test_freshness_stale_detection() -> None:
    old = (datetime.now(timezone.utc) - timedelta(minutes=90)).isoformat()
    f = compute_freshness("MENA_HOURLY", old, "MANUAL")
    assert f["is_stale"] is True
    assert f["freshness_status"] == "STALE"


def test_match_analysis_and_deterministic_analyst(temp_db: str) -> None:
    c1 = upsert_competitor("c_one", "المنافس الأول", "A1", db_path=temp_db)
    c2 = upsert_competitor("c_two", "المنافس الثاني", "A1", db_path=temp_db)
    now = datetime.now(timezone.utc).isoformat()
    publish_snapshot(
        board_type="A1_LEAGUE",
        slot_hour_utc="2026-12-08T11:00:00Z",
        observed_at_utc=now,
        entries=[
            {"competitor_id": c1["id"], "rank": 1, "score": 25000},
            {"competitor_id": c2["id"], "rank": 2, "score": 23500},
        ],
        db_path=temp_db,
    )
    m = create_match("نهائي دوري A1", "1V1", [c1["id"], c2["id"]], db_path=temp_db)
    add_match_note(m["id"], "أداء متقارب جداً في الجولة الأولى", db_path=temp_db)
    detail = get_match_detail(m["id"], db_path=temp_db)
    assert len(detail["competitors"]) == 2
    assert len(detail["notes"]) == 1

    alerts = generate_deterministic_insights(db_path=temp_db)
    assert any(a["event_type"] == "CLOSE_GAP" for a in alerts)


def test_simulation_provider_contract() -> None:
    async def _run():
        mgr = LiveEventManager()
        st = await mgr.switch_provider("simulation", "test_room")
        assert st["active_provider"] == "simulation"
        assert st["details"]["is_simulated"] is True
        await asyncio.sleep(0.2)
        events = mgr.get_events()
        assert len(events) >= 1
        assert events[0]["is_simulated"] is True
        await mgr.stop_all()

    asyncio.run(_run())


def test_fastapi_endpoints(temp_db: str) -> None:
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        slots = client.get("/api/arena/slots")
        assert slots.status_code == 200
        assert len(slots.json()) == 4

        ovs = client.get("/api/overlays")
        assert ovs.status_code == 200
        assert len(ovs.json()) == 9

        # Test Arena slot update, lazy activate/deactivate, reorder, clear
        up = client.put("/api/arena/slots/1", json={
            "handle": "test_creator",
            "display_name_ar": "مبدع تجريبي",
            "source_mode": "simulated",
            "obs_input_name": "LIVE_SRC_1",
            "stream_url": "",
            "is_authorized": True,
        })
        assert up.status_code == 200
        act = client.post("/api/arena/slots/1/activate")
        assert act.status_code == 200
        assert act.json()["is_active"] == 1
        assert act.json()["status"] == "SIMULATED"

        reordered = client.post("/api/arena/slots/reorder", json={"source_index": 1, "target_index": 2})
        assert reordered.status_code == 200
        assert reordered.json()[1]["handle"] == "test_creator"

        cleared = client.delete("/api/arena/slots/2")
        assert cleared.status_code == 200
        assert cleared.json()["handle"] == ""

        # Test bulk-parse & match score update
        bulk = client.post("/api/rankings/bulk-parse", json={"raw_text": "1, @alpha_x, 50000, ألفا\n2, @beta_y, 40000, بيتا"})
        assert bulk.status_code == 200
        assert len(bulk.json()) == 2

        # Test local settings persistence & secret masking
        s_put = client.put("/api/settings", json={
            "obs_ws_url": "ws://127.0.0.1:4455",
            "obs_ws_password": "dummy_test_password",
            "eulerstream_api_key": "dummy_euler_key",
            "tiktools_api_key": "dummy_tiktools_key",
        })
        assert s_put.status_code == 200
        body = s_put.json()
        assert body["obs_ws_password_set"] is True
        assert body["eulerstream_api_key_set"] is True
        assert body["tiktools_api_key_set"] is True
        assert "dummy_test_password" not in str(body)
        assert "dummy_euler_key" not in str(body)

        # Disconnected OBS overlay sync should fail cleanly with 400
        sync_resp = client.post("/api/obs/overlays/sync", json={})
        assert sync_resp.status_code == 400

        # Connected OBS overlay sync should query overlay_states and return 200
        from app.main import obs_client
        orig_connected = obs_client.state.connected
        orig_scenes = list(obs_client.state.scenes)
        orig_upsert = obs_client.upsert_browser_source
        orig_refresh = obs_client.refresh_state
        try:
            obs_client.state.connected = True
            obs_client.state.scenes = ["Scene"]

            async def _fake_upsert(**kwargs):
                return "created"

            async def _fake_refresh():
                return obs_client.state.to_dict()

            obs_client.upsert_browser_source = _fake_upsert  # type: ignore[method-assign]
            obs_client.refresh_state = _fake_refresh  # type: ignore[method-assign]

            ok_sync = client.post("/api/obs/overlays/sync", json={"overlay_keys": ["lower-third"]})
            assert ok_sync.status_code == 200
            assert ok_sync.json()["scene_name"] == "Scene"
            assert ok_sync.json()["results"][0]["action"] == "created"
        finally:
            obs_client.state.connected = orig_connected
            obs_client.state.scenes = orig_scenes
            obs_client.upsert_browser_source = orig_upsert  # type: ignore[method-assign]
            obs_client.refresh_state = orig_refresh  # type: ignore[method-assign]


def test_obs_upsert_browser_source() -> None:
    from app.obs_client import ObsClient

    async def _run() -> None:
        client = ObsClient()
        calls: list[tuple[str, dict | None]] = []
        existing_inputs: list[dict] = []
        scene_items: list[dict] = []

        async def fake_call(req_type: str, req_data: dict | None = None) -> dict:
            calls.append((req_type, req_data))
            if req_type == "GetInputList":
                return {"inputs": existing_inputs}
            if req_type == "GetSceneItemList":
                return {"sceneItems": scene_items}
            return {}

        client.call = fake_call  # type: ignore[method-assign]

        # 1. Not in OBS yet -> CreateInput
        res1 = await client.upsert_browser_source("Main", "[AL-SHAYEB] ticker", "http://127.0.0.1:8765/overlays/ticker.html")
        assert res1 == "created"
        assert calls[-1][0] == "CreateInput"
        assert calls[-1][1]["inputKind"] == "browser_source"

        # 2. Exists in OBS, not in target scene -> SetInputSettings + CreateSceneItem
        existing_inputs.append({"inputName": "[AL-SHAYEB] ticker"})
        res2 = await client.upsert_browser_source("Other", "[AL-SHAYEB] ticker", "http://127.0.0.1:8765/overlays/ticker.html")
        assert res2 == "linked"
        assert calls[-1][0] == "CreateSceneItem"

        # 3. Exists in OBS and in target scene -> SetInputSettings only
        scene_items.append({"sourceName": "[AL-SHAYEB] ticker"})
        res3 = await client.upsert_browser_source("Other", "[AL-SHAYEB] ticker", "http://127.0.0.1:8765/overlays/ticker.html")
        assert res3 == "updated"
        assert calls[-1][0] == "GetSceneItemList"

    asyncio.run(_run())

@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_local_bind_host_accepts_loopback(host: str) -> None:
    assert validate_local_bind_host(host) == host.lower()


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.20", "8.8.8.8", "studio.local"])
def test_local_bind_host_rejects_non_loopback(host: str) -> None:
    with pytest.raises(ValueError, match="loopback"):
        validate_local_bind_host(host)

def test_dpapi_secret_round_trip() -> None:
    import os

    if os.name != "nt":
        pytest.skip("Windows DPAPI is available only on Windows.")
    plaintext = "studio-test-secret-2026"
    protected = protect_secret(plaintext)
    assert is_protected_secret(protected)
    assert protected != plaintext
    assert unprotect_secret(protected) == plaintext


def test_local_settings_secrets_are_encrypted_at_rest(temp_db: str) -> None:
    with TestClient(app) as client:
        response = client.put(
            "/api/settings",
            json={
                "obs_ws_password": "test-obs-password",
                "eulerstream_api_key": "test-euler-key",
                "tiktools_api_key": "test-tiktools-key",
            },
        )
        assert response.status_code == 200
        assert "test-obs-password" not in response.text
        assert "test-euler-key" not in response.text
        assert "test-tiktools-key" not in response.text

    with sqlite3.connect(temp_db) as conn:
        rows = dict(conn.execute(
            "SELECT setting_key, setting_value FROM local_settings"
        ).fetchall())

    for key in ("obs_ws_password", "eulerstream_api_key", "tiktools_api_key"):
        assert is_protected_secret(rows[key])
        assert unprotect_secret(rows[key]).startswith("test-")

