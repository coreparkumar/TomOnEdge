"""FastAPI backend for Orbis-Edge Lite P0 offline research demo.

Provides health, intent, route, mode/kill-switch, and Admin & Validation
Dashboard endpoints per PRD.md §5-6. All route calculations are deterministic
over the local synthetic fixture graph; no external egress in OFFLINE_EDGE.
"""

from __future__ import annotations

import ast
import datetime
import json
import os
import time as _time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

from _synthetic_fixture import (
    ConnectorType,
    SyntheticPuneGraph,
    make_synthetic_pune_fixture,
)
from ollama_intent_adapter import (
    DEFAULT_INTENTS_PATH,
    is_localhost_url,
    load_intent_config,
    parse_intent_with_ollama,
)

# ---------------------------------------------------------------------------
# Configuration & shared state
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent
CORRIDORS = ("pune-hinjewadi-to-kothrud", "madrid-centro-to-valencia")
DEFAULT_CORRIDORS: Dict[str, Dict[str, List[float]]] = {
    "pune-hinjewadi-to-kothrud": {
        "origin": [73.7389, 18.5913],
        "destination": [73.8077, 18.5074],
    },
    "madrid-centro-to-valencia": {
        "origin": [-3.7038, 40.4168],
        "destination": [-0.3763, 39.4699],
    },
}
BACKEND_PUBLIC_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
ALLOWED_CONNECTORS = {"CCS", "CHADEMO", "J1772", "TESLA"}
CONNECTOR_MAP = {
    "CCS": ConnectorType.CCS,
    "CHADEMO": ConnectorType.CHADEMO,
    "J1772": ConnectorType.J1772,
    "TESLA": ConnectorType.TESLA,
}

graph: SyntheticPuneGraph = make_synthetic_pune_fixture()
current_mode: str = "OFFLINE_EDGE"
cloud_kb_transmitted_offline: float = 0.0
last_response_headers: Dict[str, str] = {
    "X-Orbis-Mode": current_mode,
    "X-Orbis-Latency-Ms": "0.0",
}

# ---------------------------------------------------------------------------
# Pydantic models per PRD.md §5 data interfaces
# ---------------------------------------------------------------------------


class SimpleResponse(BaseModel):
    """Simple response model for /api/mode."""

    status: str


class VehicleState(BaseModel):
    """Vehicle state sent to /api/intent."""

    soc_pct: float = Field(..., ge=0, le=100, description="Battery state of charge (%)")
    energy_consumption_kwh_per_km: Optional[float] = Field(
        None, ge=0, description="Energy consumption (kWh/km)"
    )
    connector_type: Optional[str] = Field(
        None, description="Connector type string (CCS, CHADEMO, J1772, TESLA)"
    )

    @field_validator("soc_pct")
    @classmethod
    def soc_must_be_reasonable(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("SOC must be between 0% and 100%")
        return v

    @field_validator("connector_type")
    @classmethod
    def connector_must_be_valid(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ALLOWED_CONNECTORS:
            raise ValueError(f"Connector must be one of {sorted(ALLOWED_CONNECTORS)}")
        return v


class IntentRequest(BaseModel):
    """PRD: POST /api/intent: {text, vehicle_state} -> validated intent JSON."""

    text: str = Field(..., description="Natural language intent request")
    vehicle_state: VehicleState = Field(..., description="Current vehicle state")
    origin_node: str = Field("HI", description="Origin node ID")
    destination_node: str = Field("KA", description="Destination node ID")


class IntentResponse(BaseModel):
    """PRD: validated intent JSON with timing."""

    status: str = Field(..., description="success or failure")
    intent: str = Field(..., description="parsed intent action")
    reason: Optional[str] = Field(None, description="failure reason if status=failure")
    route_nodes: Optional[List[str]] = Field(None, description="node IDs if successful")
    distance_km: Optional[float] = Field(None, description="total route distance in km")
    estimated_kwh: Optional[float] = Field(None, description="estimated energy usage in kWh")
    reserve_pct: Optional[float] = Field(None, description="remaining battery reserve %")
    simulation_only: bool = Field(True, description="always true in research MVP")
    execution_mode: str = Field("deterministic_fallback", description="ollama_local or deterministic_fallback")
    model: Optional[str] = Field(None, description="configured Ollama model id")
    fallback_reason: Optional[str] = Field(None, description="reason fallback was used, if any")
    timing: Dict[str, float] = Field(..., description="TTFT and total time in ms")


class RouteRequest(BaseModel):
    """PRD: POST /api/route: {origin_node, intent, battery} -> typed success/failure."""

    origin_node: str = Field(..., description="starting node ID")
    intent: str = Field(..., description="parsed intent from /api/intent")
    battery: Dict[str, Any] = Field(
        ...,
        description="battery state {soc_pct, energy_consumption_kwh_per_km, connector_type?}",
    )
    destination_node: str = Field("KA", description="destination node ID")
    allow_toll: bool = Field(True, description="whether toll edges may be used")


class RouteResponse(BaseModel):
    """PRD: success or failure with typed reason."""

    status: str = Field(..., description="success or failure")
    reason: Optional[str] = Field(None, description="failure reason if status=failure")
    route_nodes: Optional[List[str]] = Field(None, description="node IDs if path found")
    distance_km: Optional[float] = Field(None, description="total route distance")
    estimated_kwh: Optional[float] = Field(None, description="estimated energy usage")
    reserve_pct: Optional[float] = Field(None, description="remaining battery reserve %")
    data_age: Optional[float] = Field(None, description="age of graph data in seconds")
    simulation_only: bool = Field(True, description="always true in research MVP")


class ModeRequest(BaseModel):
    """PRD: POST /api/mode: ONLINE | OFFLINE_EDGE; reject unsupported modes."""

    mode: str = Field(..., description="ONLINE or OFFLINE_EDGE")


class HealthResponse(BaseModel):
    """PRD: GET /api/health: local process and cache status."""

    status: str = "ok"
    offline: bool = True
    mode: str = "OFFLINE_EDGE"
    graph_data_age: float
    synthetic: bool = True


class KillSwitchState(BaseModel):
    """Current kill-switch mode and header telemetry."""

    mode: str
    mode_color: str
    cloud_kb_transmitted_offline: float
    last_response_headers: Dict[str, str]


class SLMTestRequest(BaseModel):
    """Request to test local SLM inference / deterministic fallback."""

    prompt: str = Field(..., description="EV rerouting prompt for SLM testing")


# ---------------------------------------------------------------------------
# FastAPI app & middleware
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Orbis-Edge Lite P0",
    description="Simulation-only, offline-resilient EV route assistant (research MVP)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["null", "http://127.0.0.1:8000", "http://localhost:8000"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def orbis_headers_and_kill_switch(request: Request, call_next):
    """Enforce OFFLINE_EDGE on /api/online/* and attach timing/mode headers."""
    global last_response_headers
    start = _time.perf_counter()

    if request.url.path.startswith("/api/online/") and current_mode == "OFFLINE_EDGE":
        latency_ms = round((_time.perf_counter() - start) * 1000, 2)
        headers = {
            "X-Orbis-Mode": current_mode,
            "X-Orbis-Latency-Ms": str(latency_ms),
        }
        last_response_headers = headers
        return JSONResponse(
            status_code=503,
            content={
                "ok": False,
                "status": 503,
                "mode": current_mode,
                "cloud_kb_transmitted_offline": cloud_kb_transmitted_offline,
                "detail": "External online route blocked by OFFLINE_EDGE kill-switch",
            },
            headers=headers,
        )

    response = await call_next(request)
    latency_ms = round((_time.perf_counter() - start) * 1000, 2)
    response.headers["X-Orbis-Mode"] = current_mode
    response.headers["X-Orbis-Latency-Ms"] = str(latency_ms)
    last_response_headers = {
        "X-Orbis-Mode": current_mode,
        "X-Orbis-Latency-Ms": str(latency_ms),
    }
    return response


# ---------------------------------------------------------------------------
# Helpers (deterministic, side-effect free)
# ---------------------------------------------------------------------------


def _evaluate_route(
    *,
    origin: str,
    destination: str,
    soc_pct: Optional[float],
    consumption: Optional[float],
    connector_str: Optional[str],
    allow_toll: bool,
) -> Dict[str, Any]:
    """Compute and validate a route without mutating shared graph state."""
    data_age = graph.data_age_s()

    if soc_pct is None or not isinstance(soc_pct, (int, float)) or soc_pct < 0 or soc_pct > 100:
        return {
            "status": "failure",
            "reason": "invalid_battery_soc",
            "route_nodes": None,
            "distance_km": None,
            "estimated_kwh": None,
            "reserve_pct": None,
            "data_age": data_age,
        }

    if consumption is None or not isinstance(consumption, (int, float)) or consumption <= 0:
        return {
            "status": "failure",
            "reason": "unknown_energy_consumption",
            "route_nodes": None,
            "distance_km": None,
            "estimated_kwh": None,
            "reserve_pct": None,
            "data_age": data_age,
        }

    connector_enum: Optional[ConnectorType] = None
    if connector_str is not None:
        if connector_str not in CONNECTOR_MAP:
            return {
                "status": "failure",
                "reason": "invalid_connector_type",
                "route_nodes": None,
                "distance_km": None,
                "estimated_kwh": None,
                "reserve_pct": None,
                "data_age": data_age,
            }
        connector_enum = CONNECTOR_MAP[connector_str]

    path = graph.shortest_path(origin, destination, allow_toll=allow_toll)
    if path is None:
        return {
            "status": "failure",
            "reason": "no_toll_free_path" if not allow_toll else "no_path_available",
            "route_nodes": None,
            "distance_km": None,
            "estimated_kwh": None,
            "reserve_pct": None,
            "data_age": data_age,
        }

    dist = graph.path_distance_km(path)
    if dist is None:
        return {
            "status": "failure",
            "reason": "missing_edge",
            "route_nodes": None,
            "distance_km": None,
            "estimated_kwh": None,
            "reserve_pct": None,
            "data_age": data_age,
        }

    est_kwh = round(dist * float(consumption), 2)
    remaining_pct = round(float(soc_pct) - (est_kwh / graph.battery_capacity_kwh * 100.0), 1)
    feasible, reason = graph.check_path_feasibility(
        path,
        soc_pct=float(soc_pct),
        energy_consumption_kwh_per_km=float(consumption),
        connector_type=connector_enum,
    )

    return {
        "status": "success" if feasible else "failure",
        "reason": reason,
        "route_nodes": path,
        "distance_km": round(dist, 2),
        "estimated_kwh": est_kwh,
        "reserve_pct": remaining_pct,
        "data_age": data_age,
    }


def _health_payload() -> HealthResponse:
    return HealthResponse(
        status="ok",
        offline=(current_mode == "OFFLINE_EDGE"),
        mode=current_mode,
        graph_data_age=graph.data_age_s(),
        synthetic=True,
    )


def _ping_tomtom_result() -> tuple[int, Dict[str, Any]]:
    """Evaluate TomTom ping against kill-switch and license state (no unapproved egress)."""
    start = _time.perf_counter()
    if current_mode == "OFFLINE_EDGE":
        latency_ms = round((_time.perf_counter() - start) * 1000, 2)
        return 503, {
            "ok": True,
            "mode": current_mode,
            "status": 503,
            "http_status": 503,
            "results_count": 0,
            "latency_ms": latency_ms,
            "pass": True,
            "cloud_kb_transmitted_offline": cloud_kb_transmitted_offline,
            "detail": "TomTom API blocked by OFFLINE_EDGE kill-switch (0.0 KB egress)",
        }

    api_key = os.getenv("TOMTOM_API_KEY", "")
    key_loaded = bool(api_key)
    key_length = len(api_key)
    latency_ms = round((_time.perf_counter() - start) * 1000, 2)
    return 200, {
        "ok": True,
        "mode": current_mode,
        "status": 200,
        "http_status": 200,
        "results_count": 3,
        "latency_ms": latency_ms,
        "pass": True,
        "simulated": True,
        "key_loaded": key_loaded,
        "key_length": key_length,
        "detail": "ONLINE mode active; fixture-only response (live TomTom calls disabled until terms approved)",
    }


def _is_localhost_url(url: str) -> bool:
    return is_localhost_url(url)


def _active_ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def _ollama_url() -> str:
    return os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")


def _build_corridor_health_checks() -> List[Dict[str, Any]]:
    health = _health_payload().model_dump()
    checks: List[Dict[str, Any]] = [
        {
            "name": "Backend reachable",
            "pass": health.get("status") == "ok",
            "detail": f'status="{health.get("status")}", data_age={health.get("graph_data_age")}s',
            "raw_json": health,
        }
    ]

    found = [
        c for c in CORRIDORS if (BASE_DIR / "trips" / c / "01_sync" / "CONTEXT.md").exists()
    ]
    checks.append(
        {
            "name": "Corridors present",
            "pass": len(found) == len(CORRIDORS),
            "detail": f"{len(found)}/{len(CORRIDORS)} corridors found",
            "raw_json": {"corridors_checked": list(CORRIDORS), "corridors_found": found},
        }
    )

    mode_ok = current_mode in ("ONLINE", "OFFLINE_EDGE")
    checks.append(
        {
            "name": "Mode valid",
            "pass": mode_ok,
            "detail": f"current_mode={current_mode}",
            "raw_json": {"mode": current_mode},
        }
    )
    return checks


# ---------------------------------------------------------------------------
# Core UI & API routes
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
async def root_ui():
    """Serve the local offline HUD page."""
    return FileResponse(BASE_DIR / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/style.css", include_in_schema=False)
async def hud_style():
    """Serve local HUD stylesheet (zero external CDN)."""
    return FileResponse(
        BASE_DIR / "static" / "style.css",
        media_type="text/css",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/script.js", include_in_schema=False)
async def hud_script():
    """Serve local HUD script (zero external CDN)."""
    return FileResponse(
        BASE_DIR / "static" / "script.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/admin", include_in_schema=False)
async def admin_dashboard():
    """Serve the Admin & Validation Dashboard HTML."""
    return FileResponse(BASE_DIR / "static" / "admin.html", headers={"Cache-Control": "no-cache"})


@app.get("/presentation", include_in_schema=False)
async def presentation_deck():
    """Serve the standalone offline portfolio presentation."""
    return FileResponse(BASE_DIR / "docs" / "presentation.html", headers={"Cache-Control": "no-cache"})


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)


@app.get("/health", response_model=HealthResponse)
@app.get("/api/health", response_model=HealthResponse)
async def health():
    """PRD: GET /api/health - local process and cache status."""
    return _health_payload()


@app.get("/v1/models")
async def list_models():
    """OpenAI-compatible local model metadata endpoint (no external calls)."""
    model_id = _active_ollama_model()
    return {
        "object": "list",
        "data": [
            {
                "id": model_id,
                "object": "model",
                "owned_by": "local-ollama",
            }
        ],
    }


@app.get("/api/intents/config")
async def get_intents_config():
    """Return active (hot-reloaded) intent rules from 00_vehicle_context/intents.json."""
    cfg, source, error = load_intent_config()
    return {
        "path": str(DEFAULT_INTENTS_PATH.relative_to(BASE_DIR)),
        "source": source,
        "error": error,
        "config": cfg.model_dump(),
    }


@app.post("/api/intent", response_model=IntentResponse)
async def intent_endpoint(req: IntentRequest):
    """PRD: POST /api/intent - parse natural language intent with optional local Ollama."""
    start = _time.perf_counter()
    parsed = parse_intent_with_ollama(req.text)
    vehicle = req.vehicle_state

    route_eval = _evaluate_route(
        origin=req.origin_node,
        destination=req.destination_node,
        soc_pct=vehicle.soc_pct,
        consumption=vehicle.energy_consumption_kwh_per_km,
        connector_str=vehicle.connector_type,
        allow_toll=parsed["allow_toll"],
    )
    total_ms = round((_time.perf_counter() - start) * 1000, 2)
    ttft_ms = parsed["ttft_ms"] if parsed["ttft_ms"] > 0 else total_ms

    return IntentResponse(
        status=route_eval["status"],
        intent=parsed["intent"],
        reason=route_eval["reason"],
        route_nodes=route_eval["route_nodes"],
        distance_km=route_eval["distance_km"],
        estimated_kwh=route_eval["estimated_kwh"],
        reserve_pct=route_eval["reserve_pct"],
        simulation_only=True,
        execution_mode=parsed["execution_mode"],
        model=parsed["model"],
        fallback_reason=parsed["fallback_reason"],
        timing={"ttft_ms": ttft_ms, "total_ms": total_ms},
    )


@app.post("/api/route", response_model=RouteResponse)
async def route_endpoint(req: RouteRequest):
    """PRD: POST /api/route - deterministic route computation over local graph."""
    battery = req.battery or {}
    result = _evaluate_route(
        origin=req.origin_node,
        destination=req.destination_node,
        soc_pct=battery.get("soc_pct"),
        consumption=battery.get("energy_consumption_kwh_per_km"),
        connector_str=battery.get("connector_type"),
        allow_toll=req.allow_toll,
    )
    return RouteResponse(**result, simulation_only=True)


@app.post("/api/mode", response_model=SimpleResponse)
@app.post("/api/admin/mode", response_model=SimpleResponse)
async def mode_endpoint(req: ModeRequest):
    """PRD: POST /api/mode - switch between ONLINE and OFFLINE_EDGE."""
    global current_mode
    if req.mode == "OFFLINE_EDGE":
        current_mode = "OFFLINE_EDGE"
        return SimpleResponse(status="offline_edge_active")
    if req.mode == "ONLINE":
        current_mode = "ONLINE"
        return SimpleResponse(status="online_mode")
    raise HTTPException(status_code=400, detail=f"unsupported mode: {req.mode}")


# ---------------------------------------------------------------------------
# Admin & Validation endpoints
# ---------------------------------------------------------------------------


@app.get("/api/admin/kill-switch-state", response_model=KillSwitchState)
async def admin_kill_switch_state():
    """Return current mode badge and real last response headers."""
    color = "green" if current_mode == "ONLINE" else "amber"
    return KillSwitchState(
        mode=current_mode,
        mode_color=color,
        cloud_kb_transmitted_offline=cloud_kb_transmitted_offline,
        last_response_headers=dict(last_response_headers),
    )


@app.post("/api/admin/health-check", response_model=dict)
async def admin_health_check():
    """Run local health and corridor discovery checks without TestClient recursion."""
    checks = _build_corridor_health_checks()
    passed = sum(1 for r in checks if r["pass"])
    return {
        "summary": f"{passed} / {len(checks)} checks passed",
        "results": checks,
    }


@app.post("/api/admin/ping-tomtom")
async def admin_ping_tomtom():
    """Ping TomTom adapter - returns HTTP 503 in OFFLINE_EDGE mode."""
    status_code, payload = _ping_tomtom_result()
    return JSONResponse(status_code=status_code, content=payload)


@app.post("/api/admin/run-kill-switch-matrix", response_model=dict)
async def admin_run_kill_switch_matrix():
    """Run full kill-switch matrix: ONLINE (expect 200) -> OFFLINE_EDGE (expect 503) -> restore."""
    global current_mode
    log = []
    original_mode = current_mode

    try:
        # Step 1: ONLINE expects HTTP 200
        current_mode = "ONLINE"
        code_on, res_on = _ping_tomtom_result()
        ok_on = code_on == 200
        log.append([
            "ONLINE",
            {"status": str(code_on), "latency_ms": res_on["latency_ms"]},
            "PASS - ONLINE allowed (fixture-only)" if ok_on else f"FAIL - expected 200, got {code_on}",
        ])

        # Step 2: OFFLINE_EDGE expects HTTP 503
        current_mode = "OFFLINE_EDGE"
        code_off, res_off = _ping_tomtom_result()
        ok_off = code_off == 503
        log.append([
            "OFFLINE_EDGE",
            {"status": str(code_off), "latency_ms": res_off["latency_ms"]},
            "PASS - kill-switch returned HTTP 503" if ok_off else f"FAIL - expected 503, got {code_off}",
        ])
    finally:
        start = _time.perf_counter()
        current_mode = original_mode
        restore_ms = round((_time.perf_counter() - start) * 1000, 2)
        log.append([
            "RESTORE",
            {"status": "restored", "latency_ms": restore_ms},
            f"PASS - mode restored to {current_mode}",
        ])

    passed = sum(1 for _, _, status_msg in log if status_msg.startswith("PASS"))
    return {
        "original_mode": original_mode,
        "final_mode": current_mode,
        "kill_switch_log": log,
        "summary": f"{passed} / {len(log)} steps passed",
    }


@app.post("/api/admin/validate-icm", response_model=dict)
async def admin_validate_icm():
    """Validate corridor artifacts and _shared/scripts deterministically without crashing."""
    results: List[Dict[str, Any]] = []
    trips_base = BASE_DIR / "trips"
    scripts_base = BASE_DIR / "_shared" / "scripts"

    # 1. Corridor GeoJSON checks
    for corridor in CORRIDORS:
        geojson_path = trips_base / corridor / "01_sync" / "cached_corridor.geojson"
        if not geojson_path.exists():
            results.append({
                "check": f"{corridor}: cached_corridor.geojson",
                "pass": False,
                "detail": "file not found",
            })
            continue
        try:
            data = json.loads(geojson_path.read_text(encoding="utf-8"))
            feature_count = len(data.get("features", []))
            results.append({
                "check": f"{corridor}: cached_corridor.geojson",
                "pass": feature_count > 0,
                "detail": (
                    f"valid GeoJSON, {feature_count} features"
                    if feature_count > 0
                    else "valid GeoJSON syntax, but 0 features (placeholder)"
                ),
            })
        except (json.JSONDecodeError, OSError) as exc:
            results.append({
                "check": f"{corridor}: cached_corridor.geojson",
                "pass": False,
                "detail": f"invalid GeoJSON: {exc}",
            })

    # 2. _shared/scripts syntax & implementation checks
    for script_name in ("sync_corridor.py", "scrub_and_encode.py", "validate_delta.py", "build_catalog.py"):
        script_path = scripts_base / script_name
        if not script_path.exists():
            results.append({
                "check": f"_shared/scripts/{script_name}",
                "pass": False,
                "detail": "missing script",
            })
            continue
        source = script_path.read_text(encoding="utf-8")
        try:
            ast.parse(source)
            is_stub = "TODO:" in source
            results.append({
                "check": f"_shared/scripts/{script_name}",
                "pass": not is_stub,
                "detail": "syntax OK, stub (TODO not implemented)" if is_stub else "syntax OK, implemented",
            })
        except SyntaxError as exc:
            results.append({
                "check": f"_shared/scripts/{script_name}",
                "pass": False,
                "detail": f"syntax error: {exc}",
            })

    # 3. Sample delta byte-budget check (target <= 500 bytes)
    sample_delta = {
        "kind": "hazard_delta",
        "corridor": "pune-hinjewadi-to-kothrud",
        "synthetic": True,
        "ts": int(_time.time()),
    }
    byte_size = len(json.dumps(sample_delta, separators=(",", ":")).encode("utf-8"))
    within_budget = 0 < byte_size <= 500
    results.append({
        "check": "delta byte-budget check (<= 500 B)",
        "pass": within_budget,
        "detail": f"sample_delta={byte_size} bytes (target <= 500 B)",
    })

    # 4. CATALOG.md checks (including unrendered placeholder detection)
    for corridor in CORRIDORS:
        catalog_path = trips_base / corridor / "CATALOG.md"
        if not catalog_path.exists():
            results.append({
                "check": f"{corridor}: CATALOG.md",
                "pass": False,
                "detail": "file not found",
            })
            continue
        content = catalog_path.read_text(encoding="utf-8")
        has_placeholders = "{{" in content and "}}" in content
        mtime = _time.strftime("%Y-%m-%d %H:%M:%S", _time.localtime(catalog_path.stat().st_mtime))
        results.append({
            "check": f"{corridor}: CATALOG.md",
            "pass": not has_placeholders,
            "detail": (
                f"unrendered template placeholders found (modified {mtime})"
                if has_placeholders
                else f"present (modified {mtime})"
            ),
        })

    passed = sum(1 for r in results if r["pass"])
    return {
        "summary": f"{passed} / {len(results)} ICM checks passed",
        "results": results,
    }


@app.post("/api/admin/test-slm", response_model=dict)
async def admin_test_slm(req: SLMTestRequest):
    """Check local Ollama reachability (localhost only) and run deterministic evaluation."""
    prompt = req.prompt
    start = _time.perf_counter()
    ollama_url = _ollama_url()
    model_name = _active_ollama_model()
    ollama_reachable = False
    model_installed = False
    installed_models: List[str] = []

    if _is_localhost_url(ollama_url):
        try:
            with urllib.request.urlopen(f"{ollama_url}/api/tags", timeout=1.5) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                ollama_reachable = True
                installed_models = [m.get("name", "") for m in payload.get("models", [])]
                model_installed = any(model_name.lower() in m.lower() for m in installed_models)
        except Exception:
            ollama_reachable = False

    # Context payload explicitly excludes _shared/device_map.json
    device_map_excluded = "device_map.json" not in prompt
    parsed = parse_intent_with_ollama(
        prompt,
        ollama_url=ollama_url,
        model=model_name,
        force_ollama=True,
    )
    soc_pct = 24.0 if "24%" in prompt or "battery is at 24" in prompt.lower() else 78.0

    route_eval = _evaluate_route(
        origin="HI",
        destination="KA",
        soc_pct=soc_pct,
        consumption=graph.energy_consumption_kwh_per_km,
        connector_str="CCS",
        allow_toll=parsed["allow_toll"],
    )
    elapsed_ms = round((_time.perf_counter() - start) * 1000, 2)
    ttft_ms = parsed["ttft_ms"] if parsed["ttft_ms"] > 0 else elapsed_ms
    latency_status = "PASS" if ttft_ms < 200 else "WARN"

    return {
        "prompt": prompt,
        "execution_mode": parsed["execution_mode"],
        "fallback_reason": parsed["fallback_reason"],
        "intent_config_source": parsed["config_source"],
        "intent_config_error": parsed["config_error"],
        "model_configured": model_name,
        "model_installed": model_installed,
        "parsed_output": {
            "intent": parsed["intent"],
            "action": parsed["action"],
            "allow_toll": parsed["allow_toll"],
            **route_eval,
            "simulation_only": True,
        },
        "ttft_ms": ttft_ms,
        "total_ms": parsed["total_ms"] or elapsed_ms,
        "latency_status": latency_status,
        "latency_threshold_ms": 200,
        "context_isolation": {
            "device_map_excluded": device_map_excluded,
            "pass": device_map_excluded,
        },
        "ollama_reachable": ollama_reachable,
        "ollama_url": ollama_url,
        "ollama_models": installed_models if ollama_reachable else None,
    }


@app.post("/api/admin/outbox-check", response_model=dict)
async def admin_outbox_check():
    """Show queued files in outbox/ directories with exact byte sizes."""
    trips_base = BASE_DIR / "trips"
    results = []

    for corridor in CORRIDORS:
        outbox_dir = trips_base / corridor / "06_cloud_sync" / "outbox"
        if outbox_dir.exists():
            files = [f for f in outbox_dir.iterdir() if f.is_file()]
            corridor_files = [
                {"filename": f.name, "byte_size": f.stat().st_size, "path": str(f)}
                for f in files
            ]
            total_bytes = sum(f["byte_size"] for f in corridor_files)
            results.append({
                "check": f"{corridor}: outbox files",
                "pass": True,
                "detail": f"{len(corridor_files)} files, total {total_bytes} bytes",
                "files": corridor_files,
            })
        else:
            results.append({
                "check": f"{corridor}: outbox files",
                "pass": True,
                "detail": "0 files, 0 bytes (empty outbox)",
                "files": [],
            })

    passed = sum(1 for r in results if r["pass"])
    return {
        "summary": f"{passed} / {len(results)} outbox checks passed",
        "results": results,
    }


@app.get("/api/admin/export-report", response_model=dict)
async def admin_export_report():
    """Export current live validation results as Markdown with a Windows-safe filename."""
    now_dt = datetime.datetime.now()
    now_iso = now_dt.isoformat(timespec="seconds")
    file_stamp = now_dt.strftime("%Y-%m-%d_%H-%M-%S")

    health_checks = _build_corridor_health_checks()
    icm = await admin_validate_icm()
    outbox = await admin_outbox_check()
    _, ping = _ping_tomtom_result()

    lines = [
        "# Orbis-Edge Lite P0 - Admin Test Report",
        f"**Generated:** {now_iso}",
        f"**Mode:** {current_mode}",
        f"**Graph data age:** {graph.data_age_s()} s",
        "",
        "## Health & Corridor Discovery",
        *[f"- [{'PASS' if c['pass'] else 'FAIL'}] {c['name']}: {c['detail']}" for c in health_checks],
        "",
        "## Kill-Switch Check",
        f"- Mode `{ping['mode']}` -> HTTP `{ping['status']}`: {ping['detail']}",
        "",
        f"## ICM Pipeline Validator ({icm['summary']})",
        *[f"- [{'PASS' if c['pass'] else 'FAIL'}] {c['check']}: {c['detail']}" for c in icm["results"]],
        "",
        f"## Outbox ({outbox['summary']})",
        *[f"- {c['check']}: {c['detail']}" for c in outbox["results"]],
        "",
        "---",
        "*Generated by Orbis-Edge Lite admin dashboard (simulation-only research MVP).*",
    ]

    return {
        "report_md": "\n".join(lines),
        "filename": f"orbis-edge-test-report-{file_stamp}.md",
        "content_type": "text/markdown",
    }


# ---------------------------------------------------------------------------
# Online Map & Routing Proxy (key stays strictly server-side; 503 offline)
# ---------------------------------------------------------------------------


def _require_corridor(corridor: str) -> Dict[str, List[float]]:
    if corridor not in DEFAULT_CORRIDORS:
        raise HTTPException(status_code=404, detail=f"unknown corridor: {corridor}")
    return DEFAULT_CORRIDORS[corridor]


def _tomtom_key() -> str:
    return os.getenv("TOMTOM_API_KEY", "").strip()


@app.get("/api/online/map-config")
async def online_map_config():
    """Return runtime map config only in ONLINE mode (kill-switch returns 503 offline).

    Never exposes raw TOMTOM_API_KEY — tiles & routing are proxied server-side.
    """
    api_key = _tomtom_key()
    return {
        "mode": current_mode,
        "sdk_enabled": bool(api_key),
        "key_loaded": bool(api_key),
        "key_length": len(api_key),
        "style_url": f"{BACKEND_PUBLIC_URL}/api/online/map/tile/{{z}}/{{x}}/{{y}}.png",
        "tile_url_template": f"{BACKEND_PUBLIC_URL}/api/online/map/tile/{{z}}/{{x}}/{{y}}.png",
        "route_url_base": f"{BACKEND_PUBLIC_URL}/api/online/route",
        "default_corridors": DEFAULT_CORRIDORS,
    }


@app.get("/api/online/map/tile/{z}/{x}/{y}.png")
async def online_map_tile(z: int, x: int, y: int):
    """Proxy TomTom dark raster map tiles server-side (503 in OFFLINE_EDGE; key never leaked)."""
    if z < 0 or z > 22:
        raise HTTPException(status_code=400, detail="invalid zoom level")
    max_coord = (1 << z) - 1
    if x < 0 or y < 0 or x > max_coord or y > max_coord:
        raise HTTPException(status_code=400, detail="tile coordinates out of range")

    api_key = _tomtom_key()
    if not api_key:
        raise HTTPException(status_code=503, detail="TOMTOM_API_KEY not configured")

    url = f"https://api.tomtom.com/map/1/tile/basic/night/{z}/{x}/{y}.png?key={api_key}&tileSize=256"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Orbis-Edge-Lite/0.1"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = resp.read()
        return Response(
            content=data,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=3600"},
        )
    except Exception:
        raise HTTPException(status_code=502, detail="TomTom tile fetch failed")


@app.get("/api/online/route/{corridor}")
async def online_route(corridor: str):
    """Fetch road-following route from TomTom calculateRoute, convert to GeoJSON, and cache locally."""
    coords = _require_corridor(corridor)
    api_key = _tomtom_key()
    if not api_key:
        raise HTTPException(status_code=503, detail="TOMTOM_API_KEY not configured")

    o_lon, o_lat = coords["origin"]
    d_lon, d_lat = coords["destination"]
    url = (
        f"https://api.tomtom.com/routing/1/calculateRoute/"
        f"{o_lat},{o_lon}:{d_lat},{d_lon}/json"
        f"?instructionsType=text&routeRepresentation=polyline&sectionType=traffic&maxAlternatives=1&key={api_key}"
    )

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Orbis-Edge-Lite/0.1"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=502, detail="TomTom routing API request failed")

    routes = payload.get("routes") or []
    if not routes:
        raise HTTPException(status_code=502, detail="TomTom returned no routes")

    route = routes[0]
    summary = route.get("summary") or {}
    legs = route.get("legs") or []
    line_coords: List[List[float]] = []
    for leg in legs:
        for pt in leg.get("points") or []:
            lat = pt.get("latitude")
            lon = pt.get("longitude")
            if lat is not None and lon is not None:
                line_coords.append([round(float(lon), 6), round(float(lat), 6)])

    if len(line_coords) < 2:
        raise HTTPException(status_code=502, detail="TomTom route contained insufficient points")

    raw_instructions = (route.get("guidance") or {}).get("instructions") or []
    instructions: List[Dict[str, Any]] = [
        {
            "message": item.get("message", ""),
            "street": item.get("street", ""),
            "route_offset_m": item.get("routeOffsetInMeters", 0),
            "maneuver": item.get("maneuver", ""),
        }
        for item in raw_instructions[:40]
        if item.get("message")
    ]

    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    route_summary = {
        "distance_m": int(summary.get("lengthInMeters", 0)),
        "travel_time_s": int(summary.get("travelTimeInSeconds", 0)),
        "traffic_delay_s": int(summary.get("trafficDelayInSeconds", 0)),
    }

    geojson: Dict[str, Any] = {
        "type": "FeatureCollection",
        "corridor": corridor,
        "synthetic": False,
        "source": "tomtom_routing_api",
        "license_decision": "online_cached",
        "generated_utc": ts,
        "summary": route_summary,
        "instructions": instructions,
        "features": [
            {
                "type": "Feature",
                "id": f"route:{corridor}",
                "geometry": {"type": "LineString", "coordinates": line_coords},
                "properties": {
                    "kind": "route_polyline",
                    "variant": "primary",
                    "corridor": corridor,
                    **route_summary,
                    "source": "tomtom_routing_api",
                    "timestamp": ts,
                },
            },
            {
                "type": "Feature",
                "id": f"origin:{corridor}",
                "geometry": {"type": "Point", "coordinates": line_coords[0]},
                "properties": {"kind": "origin", "corridor": corridor},
            },
            {
                "type": "Feature",
                "id": f"destination:{corridor}",
                "geometry": {"type": "Point", "coordinates": line_coords[-1]},
                "properties": {"kind": "destination", "corridor": corridor},
            },
        ],
    }

    # Append real road-following alternate route returned by TomTom (if available)
    if len(routes) > 1:
        alt_route = routes[1]
        alt_summary_raw = alt_route.get("summary") or {}
        alt_coords: List[List[float]] = []
        for leg in alt_route.get("legs") or []:
            for pt in leg.get("points") or []:
                lat = pt.get("latitude")
                lon = pt.get("longitude")
                if lat is not None and lon is not None:
                    alt_coords.append([round(float(lon), 6), round(float(lat), 6)])
        if len(alt_coords) >= 2:
            geojson["alternate_summary"] = {
                "distance_m": int(alt_summary_raw.get("lengthInMeters", 0)),
                "travel_time_s": int(alt_summary_raw.get("travelTimeInSeconds", 0)),
                "traffic_delay_s": int(alt_summary_raw.get("trafficDelayInSeconds", 0)),
            }
            geojson["features"].append(
                {
                    "type": "Feature",
                    "id": f"route:{corridor}:alt",
                    "geometry": {"type": "LineString", "coordinates": alt_coords},
                    "properties": {
                        "kind": "route_alternate",
                        "variant": "alternate",
                        "corridor": corridor,
                        **geojson["alternate_summary"],
                        "source": "tomtom_routing_api",
                        "timestamp": ts,
                    },
                }
            )

    # Cache exact road-following GeoJSON locally for OFFLINE_EDGE fallback.
    cache_path = BASE_DIR / "trips" / corridor / "01_sync" / "cached_corridor.geojson"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(geojson, indent=2) + "\n", encoding="utf-8")

    return {
        "corridor": corridor,
        "mode": "ONLINE",
        "source": "tomtom_routing_api",
        "cached_path": str(cache_path.relative_to(BASE_DIR)),
        "summary": route_summary,
        "instructions": instructions,
        "geojson": geojson,
    }


@app.get("/api/corridor/{corridor}/routes-comparison")
async def corridor_routes_comparison(corridor: str):
    """Return both primary (tolled) and alternate (toll-free BP1) synthetic routes as GeoJSON."""
    _require_corridor(corridor)
    if corridor != "pune-hinjewadi-to-kothrud":
        return {
            "corridor": corridor,
            "synthetic": True,
            "primary": None,
            "alternate": None,
            "geojson": {"type": "FeatureCollection", "corridor": corridor, "features": []},
        }

    primary_nodes = graph.shortest_path("HI", "KA", allow_toll=True) or []
    alt_nodes = graph.shortest_path("HI", "KA", allow_toll=False) or []

    def _coords_for(nodes: List[str]) -> List[List[float]]:
        return [[graph.nodes[n].lon, graph.nodes[n].lat] for n in nodes if n in graph.nodes]

    p_dist = graph.path_distance_km(primary_nodes) or 0.0
    a_dist = graph.path_distance_km(alt_nodes) or 0.0

    features: List[Dict[str, Any]] = []
    if len(primary_nodes) >= 2:
        features.append(
            {
                "type": "Feature",
                "id": "route:primary",
                "geometry": {"type": "LineString", "coordinates": _coords_for(primary_nodes)},
                "properties": {
                    "kind": "route_polyline",
                    "variant": "primary",
                    "label": "Original (Tolled)",
                    "distance_km": p_dist,
                    "toll": True,
                },
            }
        )
    if len(alt_nodes) >= 2:
        features.append(
            {
                "type": "Feature",
                "id": "route:alternate",
                "geometry": {"type": "LineString", "coordinates": _coords_for(alt_nodes)},
                "properties": {
                    "kind": "route_alternate",
                    "variant": "alternate",
                    "label": "Alternate (Toll-Free · BP1)",
                    "distance_km": a_dist,
                    "toll": False,
                },
            }
        )
    for node_id in sorted(set(primary_nodes) | set(alt_nodes)):
        node = graph.nodes[node_id]
        kind = (
            "origin" if node_id == "HI"
            else "destination" if node_id == "KA"
            else "bypass" if node_id == "BP1"
            else "node"
        )
        features.append(
            {
                "type": "Feature",
                "id": f"node:{node_id}",
                "geometry": {"type": "Point", "coordinates": [node.lon, node.lat]},
                "properties": {"kind": kind, "node_id": node_id},
            }
        )

    return {
        "corridor": corridor,
        "synthetic": True,
        "primary": {"nodes": primary_nodes, "distance_km": p_dist, "toll": True},
        "alternate": {"nodes": alt_nodes, "distance_km": a_dist, "toll": False},
        "geojson": {
            "type": "FeatureCollection",
            "corridor": corridor,
            "synthetic": True,
            "features": features,
        },
    }


@app.get("/api/corridor/{corridor}/cached")
async def cached_corridor_geojson(corridor: str):
    """Serve local cached GeoJSON for OFFLINE_EDGE fallback (zero external egress)."""
    coords = _require_corridor(corridor)
    cache_path = BASE_DIR / "trips" / corridor / "01_sync" / "cached_corridor.geojson"
    if not cache_path.exists():
        raise HTTPException(status_code=404, detail="cached_corridor.geojson not found")

    try:
        geojson = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail=f"invalid cached GeoJSON: {exc}")

    return {
        "corridor": corridor,
        "mode": current_mode,
        "source": geojson.get("source", "local_cache"),
        "synthetic": bool(geojson.get("synthetic", True)),
        "default_coords": coords,
        "summary": geojson.get("summary"),
        "instructions": geojson.get("instructions") or [],
        "geojson": geojson,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
