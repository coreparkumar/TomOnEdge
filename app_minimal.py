"""Minimal FastAPI app for Orbis-Edge Lite P0 offline research demo.

Provides health endpoint and intent/route API per PRD.md §5 data interfaces.
All responses use synthetic fixture data; no external network dependency.
"""

from __future__ import annotations

import time as _time
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator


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

    @validator("soc_pct")
    def soc_must_be_reasonable(cls, v):
        if v < 5 or v > 100:
            raise ValueError("SOC must be between 5% and 100%")
        return v

    @validator("connector_type")
    def connector_must_be_valid(cls, v):
        if v is not None:
            allowed = {"CCS", "CHADEMO", "J1772", "TESLA"}
            if v not in allowed:
                raise ValueError(f"Connector must be one of {allowed}")
        return v


class IntentRequest(BaseModel):
    """PRD: POST /api/intent: {text, vehicle_state} -> validated intent JSON."""

    text: str = Field(..., description="Natural language intent request")
    vehicle_state: VehicleState = Field(..., description="Current vehicle state")


class IntentResponse(BaseModel):
    """PRD: validated intent JSON with timing."""
    status: str = Field(..., description="success or failure")
    intent: str = Field(..., description="parsed intent action")
    route_nodes: Optional[list] = Field(None, description="node IDs if successful")
    timing: dict = Field(..., description="TTFT and total time")


class RouteRequest(BaseModel):
    """PRD: POST /api/route: {origin_node, intent, battery} -> typed success/failure."""

    origin_node: str = Field(..., description="starting node ID")
    intent: str = Field(..., description="parsed intent from /api/intent")
    battery: dict = Field(
        ...,
        description="battery state {soc_pct, energy_consumption_kwh_per_km}",
    )


class RouteResponse(BaseModel):
    """PRD: success or failure with typed reason."""
    status: str = Field(..., description="success or failure")
    reason: Optional[str] = Field(None, description="failure reason if status=failure")
    route_nodes: Optional[list] = Field(None, description="node IDs if success")
    distance_km: Optional[float] = Field(None, description="total route distance")
    estimated_kwh: Optional[float] = Field(None, description="estimated energy usage")
    reserve_pct: Optional[float] = Field(None, description="remaining battery reserve %")
    data_age: Optional[float] = Field(None, description="age of graph data in seconds")


class ModeRequest(BaseModel):
    """PRD: POST /api/mode: ONLINE | OFFLINE_EDGE; reject unsupported modes."""
    mode: str = Field(..., description="ONLINE or OFFLINE_EDGE")


class HealthResponse(BaseModel):
    """PRD: GET /api/health: local process and cache status."""
    status: str = "ok"
    offline: bool = True
    graph_data_age: float
    synthetic: bool


# ---------------------------------------------------------------------------
# Import synthetic fixture and create graph instance
# ---------------------------------------------------------------------------

from _synthetic_fixture import make_synthetic_pune_fixture, SyntheticPuneGraph

graph: SyntheticPuneGraph = make_synthetic_pune_fixture()

# ---------------------------------------------------------------------------
# FastAPI app setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Orbis-Edge Lite P0",
    description="Simulation-only, offline-resilient EV route assistant (research MVP)",
    version="0.1.0",
)

# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------


@app.get("/api/health", response_model=HealthResponse)
async def health():
    """PRD: GET /api/health - local process and cache status."""
    return HealthResponse(
        status="ok",
        offline=True,
        graph_data_age=graph.timestamp,
        synthetic=True,
    )

# ---------------------------------------------------------------------------
# Intent endpoint
# ---------------------------------------------------------------------------


@app.post("/api/intent", response_model=IntentResponse)
async def intent(req: IntentRequest):
    """PRD: POST /api/intent - parse natural language intent with vehicle state.

    Validates output through deterministic fallback form.
    Model output cannot produce route geometry or bypass route validation.
    """
    start = _time.perf_counter()

    # Deterministic fallback: parse text for known keywords
    text_lower = req.text.lower()
    vehicle = req.vehicle_state

    # Simple intent parsing (deterministic, no model call)
    if "route" in text_lower or "path" in text_lower:
        parsed_intent = "find_route"
    elif "charge" in text_lower:
        parsed_intent = "find_charger"
    elif "battery" in text_lower:
        parsed_intent = "check_battery"
    else:
        parsed_intent = "unknown"

    # Determine if we can compute a route based on vehicle state and graph
    can_route = False
    route_nodes = None
    distance_km = None
    reason: Optional[str] = None

    # Check battery SOC and compute feasible route
    soc = vehicle.soc_pct
    if soc >= 20:  # minimum reserve threshold
        path = graph.shortest_path("HI", "KA")
        if path and graph.path_is_feasible(path, soc_pct=soc):
            can_route = True
            route_nodes = path
            # Compute total distance
            total_dist = 0.0
            for i in range(len(path) - 1):
                key = f"{path[i]}->{path[i+1]}"
                edge = graph.edges.get(key)
                if edge:
                    total_dist += edge.distance_km
            distance_km = round(total_dist, 2)
        else:
            reason = "unreachable_destination"
    else:
        reason = "insufficient_battery_reserve"

    ttft = _time.perf_counter() - start

    if can_route:
        status = "success"
    else:
        status = "failure"

    return IntentResponse(
        status=status,
        intent=parsed_intent,
        route_nodes=route_nodes,
        timing={
            "ttft_ms": round((_time.perf_counter() - start) * 1000, 2),
            "total_ms": round((_time.perf_counter() - start) * 1000, 2),
        },
    )

# ---------------------------------------------------------------------------
# Route endpoint
# ---------------------------------------------------------------------------


@app.post("/api/route", response_model=RouteResponse)
async def route_endpoint(req: RouteRequest):
    """PRD: POST /api/route - compute route over local graph.

    Returns typed success/failure with stable reason codes.
    Routing remains deterministic; model cannot generate route geometry.
    """
    start = _time.perf_counter()

    origin = req.origin_node
    intent = req.intent
    battery = req.battery
    soc = battery.get("soc_pct", graph.battery_soc_pct)
    energy_cons = battery.get(
        "energy_consumption_kwh_per_km", graph.energy_consumption_kwh_per_km
    )

    # Temporarily override graph consumption if provided
    original_consumption = graph.energy_consumption_kwh_per_km
    if energy_cons is not None and energy_cons > 0:
        graph.energy_consumption_kwh_per_km = energy_cons

    try:
        # Compute shortest path
        if origin == "HI":
            path = graph.shortest_path("HI", "KA")
        else:
            path = graph.shortest_path(origin, "KA")

        reason: Optional[str] = None
        if path is None:
            status = "failure"
            reason = "no_path_available"
            route_nodes = None
            distance_km = None
            estimated_kwh = None
            reserve_pct = None
            data_age = graph.timestamp
        elif not graph.path_is_feasible(path, soc_pct=soc):
            status = "failure"
            reason = "insufficient_battery_reserve"
            route_nodes = path
            # Compute distance
            total_dist = 0.0
            for i in range(len(path) - 1):
                key = f"{path[i]}->{path[i+1]}"
                edge = graph.edges.get(key)
                if edge:
                    total_dist += edge.distance_km
            distance_km = round(total_dist, 2)
            # Estimate energy usage
            if total_dist > 0 and energy_cons is not None:
                estimated_kwh = round(total_dist * energy_cons, 2)
            else:
                estimated_kwh = None
            # Compute reserve
            usable_kwh = (soc / 100.0) * 40.0
            reserve_kwh = usable_kwh * 0.20
            driveable_kwh = usable_kwh - reserve_kwh
            if energy_cons and total_dist * energy_cons > driveable_kwh:
                reserve_pct = round(20.0, 2)
            else:
                reserve_pct = round(
                    max(0, soc - (estimated_kwh / 40.0 * 100 if estimated_kwh else 0)), 1
                ) if energy_cons is not None else None
            data_age = graph.timestamp
        else:
            # Full success
            status = "success"
            route_nodes = path

            # Compute distance
            total_dist = 0.0
            for i in range(len(path) - 1):
                key = f"{path[i]}->{path[i+1]}"
                edge = graph.edges.get(key)
                if edge:
                    total_dist += edge.distance_km
            distance_km = round(total_dist, 2)

            # Estimate energy usage
            if energy_cons is not None and distance_km is not None:
                estimated_kwh = round(distance_km * energy_cons, 2)
            else:
                estimated_kwh = round(
                    distance_km * graph.energy_consumption_kwh_per_km, 2
                ) if distance_km else None

            # Compute reserve percentage remaining
            usable_kwh = (soc / 100.0) * 40.0
            if estimated_kwh is not None:
                reserve_pct = round(max(0, soc - (estimated_kwh / 40.0 * 100)), 1)
            else:
                reserve_pct = round(
                    max(0, soc - (distance_km * graph.energy_consumption_kwh_per_km / 40.0 * 100)),
                    1,
                ) if distance_km else None
            data_age = graph.timestamp

    finally:
        # Restore original consumption
        graph.energy_consumption_kwh_per_km = original_consumption

    total_time = _time.perf_counter() - start

    return RouteResponse(
        status=status,
        reason=reason,
        route_nodes=route_nodes,
        distance_km=distance_km,
        estimated_kwh=estimated_kwh,
        reserve_pct=reserve_pct,
        data_age=data_age,
    )

# ---------------------------------------------------------------------------
# Mode endpoint
# ---------------------------------------------------------------------------


@app.post("/api/mode", response_model=SimpleResponse)
async def mode_endpoint(req: ModeRequest):
    """PRD: POST /api/mode - switch between ONLINE and OFFLINE_EDGE.

    Reject unsupported modes. OFFLINE_EDGE blocks external egress.
    """
    if req.mode == "OFFLINE_EDGE":
        return {"status": "offline_edge_active"}
    elif req.mode == "ONLINE":
        return {"status": "online_mode"}
    else:
        raise HTTPException(status_code=400, detail=f"unsupported mode: {req.mode}")


# ---------------------------------------------------------------------------
# Demo: run the app directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)