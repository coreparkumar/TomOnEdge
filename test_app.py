#!/usr/bin/env python3
"""Focused smoke & contract verification for app.py."""

import sys

sys.path.insert(0, ".")
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def main() -> None:
    print("=== Testing app.py contracts ===")

    # 1. Core UI / health / models routes
    assert client.get("/").status_code == 200
    assert client.get("/style.css").status_code == 200
    assert client.get("/script.js").status_code == 200
    assert client.get("/admin").status_code == 200
    assert client.get("/favicon.ico").status_code == 204

    h1 = client.get("/health")
    h2 = client.get("/api/health")
    assert h1.status_code == 200 and h2.status_code == 200
    assert h2.json()["status"] == "ok"
    assert h2.json()["graph_data_age"] < 60.0
    assert h2.json()["offline"] is True

    models = client.get("/v1/models")
    assert models.status_code == 200
    assert models.json()["data"][0]["id"]

    # 2. Mode & kill-switch enforcement
    assert client.post("/api/mode", json={"mode": "INVALID"}).status_code == 400
    assert client.post("/api/mode", json={"mode": "OFFLINE_EDGE"}).status_code == 200
    assert client.post("/api/admin/mode", json={"mode": "OFFLINE_EDGE"}).status_code == 200
    assert client.get("/api/online/test").status_code == 503

    ping_off = client.post("/api/admin/ping-tomtom")
    assert ping_off.status_code == 503
    assert ping_off.json()["http_status"] == 503
    assert ping_off.json()["pass"] is True

    # 3. Deterministic routing & fail-closed checks
    r_ok = client.post(
        "/api/route",
        json={
            "origin_node": "HI",
            "intent": "find_route",
            "battery": {"soc_pct": 78, "energy_consumption_kwh_per_km": 0.2, "connector_type": "CCS"},
        },
    ).json()
    assert r_ok["status"] == "success"
    assert r_ok["route_nodes"] == ["HI", "IC1", "IC2", "KA"]
    assert r_ok["distance_km"] == 12.8
    assert r_ok["estimated_kwh"] == 2.56
    assert r_ok["reserve_pct"] == 71.6
    assert r_ok["simulation_only"] is True

    r_low = client.post(
        "/api/route",
        json={
            "origin_node": "HI",
            "intent": "find_route",
            "battery": {"soc_pct": 24, "energy_consumption_kwh_per_km": 0.2},
        },
    ).json()
    assert r_low["status"] == "failure"
    assert r_low["reason"] == "insufficient_battery_reserve"

    r_no_cons = client.post(
        "/api/route",
        json={"origin_node": "HI", "intent": "find_route", "battery": {"soc_pct": 78}},
    ).json()
    assert r_no_cons["status"] == "failure"
    assert r_no_cons["reason"] == "unknown_energy_consumption"

    r_notoll = client.post(
        "/api/route",
        json={
            "origin_node": "HI",
            "intent": "find_route",
            "allow_toll": False,
            "battery": {"soc_pct": 78, "energy_consumption_kwh_per_km": 0.2, "connector_type": "CCS"},
        },
    ).json()
    assert r_notoll["status"] == "success"
    assert r_notoll["route_nodes"] == ["HI", "IC1", "BP1", "IC2", "KA"]
    assert r_notoll["distance_km"] == 15.4
    assert r_notoll["estimated_kwh"] == 3.08
    assert r_notoll["reserve_pct"] == 70.3

    r_notoll_tight = client.post(
        "/api/route",
        json={
            "origin_node": "HI",
            "intent": "find_route",
            "allow_toll": False,
            "battery": {"soc_pct": 27, "energy_consumption_kwh_per_km": 0.2, "connector_type": "CCS"},
        },
    ).json()
    assert r_notoll_tight["status"] == "failure"
    assert r_notoll_tight["reason"] == "insufficient_battery_reserve"
    assert r_notoll_tight["route_nodes"] == ["HI", "IC1", "BP1", "IC2", "KA"]

    # 4. Intent endpoint & configurable intents.json
    cfg_res = client.get("/api/intents/config")
    assert cfg_res.status_code == 200
    assert cfg_res.json()["source"] == "file"
    assert cfg_res.json()["error"] is None

    intent_res = client.post(
        "/api/intent",
        json={
            "text": "Find a toll-free charger",
            "vehicle_state": {"soc_pct": 78, "energy_consumption_kwh_per_km": 0.2, "connector_type": "CCS"},
        },
    ).json()
    assert intent_res["intent"] == "find_charger"
    assert intent_res["status"] == "success"
    assert intent_res["route_nodes"] == ["HI", "IC1", "BP1", "IC2", "KA"]
    assert intent_res["distance_km"] == 15.4

    # 5. Admin panels
    ks = client.get("/api/admin/kill-switch-state")
    assert ks.status_code == 200
    assert ks.json()["mode"] == "OFFLINE_EDGE"

    hc = client.post("/api/admin/health-check")
    assert hc.status_code == 200
    assert hc.json()["summary"] == "3 / 3 checks passed"
    assert hc.json()["results"][1]["detail"] == "2/2 corridors found"

    mx = client.post("/api/admin/run-kill-switch-matrix")
    assert mx.status_code == 200
    assert mx.json()["summary"] == "3 / 3 steps passed"
    assert mx.json()["final_mode"] == "OFFLINE_EDGE"

    icm = client.post("/api/admin/validate-icm")
    assert icm.status_code == 200
    print(f"ICM summary: {icm.json()['summary']}")

    slm = client.post("/api/admin/test-slm", json={"prompt": "Battery is at 24%, find a charger"})
    assert slm.status_code == 200
    assert slm.json()["execution_mode"] == "deterministic_fallback"
    assert slm.json()["parsed_output"]["reason"] == "insufficient_battery_reserve"
    assert slm.json()["context_isolation"]["pass"] is True

    outbox = client.post("/api/admin/outbox-check")
    assert outbox.status_code == 200

    export = client.get("/api/admin/export-report")
    assert export.status_code == 200
    assert ":" not in export.json()["filename"]
    assert "To be populated" not in export.json()["report_md"]

    print("=== All app.py assertions passed! ===")


if __name__ == "__main__":
    main()
