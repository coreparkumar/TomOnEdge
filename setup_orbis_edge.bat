@echo off
setlocal enabledelayedexpansion

echo ============================================================================
echo   Orbis-Edge Workspace Scaffolder (TomOnEdge/orbis-edge)
echo   Folder-Agent ICM Dual-Loop Architecture + Dual Corridors (Pune ^& Madrid)
echo ============================================================================
echo.

set "ROOT=D:\GitHub\TomOnEdge"
if not exist "%ROOT%" (
    echo [ERROR] "%ROOT%" does not exist. Please check the path.
    pause
    exit /b 1
)

echo [INFO] Scaffolding directly inside "%ROOT%" ^(preserving .git and README.md^)...
echo.

:: 1. Core directories
echo [1/4] Creating root and shared directories...
mkdir "%ROOT%\_tools" 2>nul
mkdir "%ROOT%\00_vehicle_context" 2>nul
mkdir "%ROOT%\trips" 2>nul

:: 2. Corridor directories (Pune testbed + Madrid showcase)
echo [2/4] Creating dual-corridor ICM stage folders...
for %%C in (pune-hinjewadi-to-kothrud madrid-centro-to-valencia) do (
    set "TRIP=%ROOT%\trips\%%C"
    mkdir "!TRIP!" 2>nul
    mkdir "!TRIP!\01_sync" 2>nul
    mkdir "!TRIP!\02_sensing\raw_events" 2>nul
    mkdir "!TRIP!\03_sanitization\clean_deltas" 2>nul
    mkdir "!TRIP!\04_edge_decision\reroutes" 2>nul
    mkdir "!TRIP!\05_verification" 2>nul
    mkdir "!TRIP!\06_cloud_sync\outbox" 2>nul
)

:: 3. Root contract, _tools scripts, and 00_vehicle_context files
echo [3/4] Creating AGENTS.md, _tools stubs, and vehicle context files...

if not exist "%ROOT%\AGENTS.md" (
    > "%ROOT%\AGENTS.md" (
        echo # AGENTS.md — Orbis-Edge Global Contract
        echo.
        echo ## System Overview
        echo Orbis-Edge is a local-first, offline-resilient automotive co-pilot using Folder-Agent ICM architecture.
        echo Target Hardware: AMD Ryzen 7 7445HS, 16 GB RAM, NVIDIA RTX 4050 6 GB VRAM ^(Windows 64-bit^).
        echo.
        echo ## Safety ^& Resource Invariants
        echo - Max VRAM Budget: 3.0 GB
        echo - Max Offline Intent Latency: 200 ms TTFT
        echo - Offline Isolation: Stage 04_edge_decision MUST have ZERO external network access.
        echo - Privacy ^(GDPR^): Zero raw video/images/plates leave the device. Only ~200-byte OpenLR-style JSON deltas are queued.
        echo - Identity Wall: `_tools/device_map.json` is excluded from all SLM prompts.
    )
)

if not exist "%ROOT%\_tools\sync_corridor.py" (
    > "%ROOT%\_tools\sync_corridor.py" (
        echo """Deterministic corridor sync via TomTom Maps MCP / Routing / Snap to Roads."""
        echo import json
        echo from pathlib import Path
        echo.
        echo def main^(^):
        echo     print^("TODO: Implement TomTom MCP corridor sync and save to 01_sync/cached_corridor.geojson"^)
        echo.
        echo if __name__ == "__main__":
        echo     main^(^)
    )
)

if not exist "%ROOT%\_tools\scrub_and_encode.py" (
    > "%ROOT%\_tools\scrub_and_encode.py" (
        echo """Deterministic PII scrubbing and ~200-byte OpenLR-style JSON delta encoder."""
        echo import json
        echo.
        echo def main^(^):
        echo     print^("TODO: Scrub raw detections and emit clean ~200B JSON deltas into 03_sanitization/clean_deltas/"^)
        echo.
        echo if __name__ == "__main__":
        echo     main^(^)
    )
)

if not exist "%ROOT%\_tools\validate_delta.py" (
    > "%ROOT%\_tools\validate_delta.py" (
        echo """Deterministic validator for schema, coordinate bounds, confidence, and ^<500B byte budget."""
        echo import json
        echo.
        echo def main^(^):
        echo     print^("TODO: Validate deltas and write 05_verification/validation_report.md"^)
        echo.
        echo if __name__ == "__main__":
        echo     main^(^)
    )
)

if not exist "%ROOT%\_tools\build_catalog.py" (
    > "%ROOT%\_tools\build_catalog.py" (
        echo """Deterministic generator for human-readable CATALOG.md manifests across corridors."""
        echo from pathlib import Path
        echo.
        echo def main^(^):
        echo     print^("TODO: Scan trip stages and update CATALOG.md"^)
        echo.
        echo if __name__ == "__main__":
        echo     main^(^)
    )
)

if not exist "%ROOT%\_tools\device_map.json" (
    > "%ROOT%\_tools\device_map.json" (
        echo {
        echo   "device_profile": "consumer_edge_proxy_rtx4050",
        echo   "vram_limit_gb": 3.0,
        echo   "ram_limit_gb": 4.0,
        echo   "ttft_target_ms": 200,
        echo   "note": "ISOLATED FILE - NEVER LOAD INTO SLM PROMPTS"
        echo }
    )
)

if not exist "%ROOT%\00_vehicle_context\telemetry.json" (
    > "%ROOT%\00_vehicle_context\telemetry.json" (
        echo {
        echo   "battery_soc_pct": 24,
        echo   "connector_type": "CCS2",
        echo   "min_reserve_pct": 20,
        echo   "speed_kmh": 0,
        echo   "heading_deg": 0
        echo }
    )
)

if not exist "%ROOT%\00_vehicle_context\network_status.json" (
    > "%ROOT%\00_vehicle_context\network_status.json" (
        echo {
        echo   "mode": "ONLINE",
        echo   "cloud_kb_transmitted_offline": 0.0
        echo }
    )
)

:: 4. Per-corridor CATALOG.md and STAGE.md files
echo [4/4] Creating CATALOG.md and STAGE.md files for Pune and Madrid corridors...
for %%C in (pune-hinjewadi-to-kothrud madrid-centro-to-valencia) do (
    set "TRIP=%ROOT%\trips\%%C"

    if not exist "!TRIP!\CATALOG.md" (
        > "!TRIP!\CATALOG.md" (
            echo # CATALOG — %%C
            echo.
            echo ^| Stage ^| Status ^| Network Scope ^| Primary Artifact ^|
            echo ^| :--- ^| :--- ^| :--- ^| :--- ^|
            echo ^| 01_sync ^| Pending ^| ONLINE ONLY ^| cached_corridor.geojson ^|
            echo ^| 02_sensing ^| Pending ^| OFFLINE ^| raw_events/ ^|
            echo ^| 03_sanitization ^| Pending ^| OFFLINE ^| clean_deltas/ ^|
            echo ^| 04_edge_decision ^| Ready ^| ZERO NETWORK ^| reroutes/trip_ev_reroute.md ^|
            echo ^| 05_verification ^| Ready ^| ZERO NETWORK ^| validation_report.md ^|
            echo ^| 06_cloud_sync ^| Pending ^| RECONNECT ONLY ^| outbox/ ^|
        )
    )

    if not exist "!TRIP!\01_sync\STAGE.md" (
        > "!TRIP!\01_sync\STAGE.md" (
            echo # Stage 01: Sync ^& Pre-Caching
            echo **Network Entitlement:** ONLINE ONLY ^(tomtom-maps-mcp, Routing, Snap to Roads^)
            echo **Output:** `cached_corridor.geojson`
        )
    )
    if not exist "!TRIP!\01_sync\cached_corridor.geojson" (
        > "!TRIP!\01_sync\cached_corridor.geojson" (
            echo {"type": "FeatureCollection", "corridor": "%%C", "features": []}
        )
    )

    if not exist "!TRIP!\02_sensing\STAGE.md" (
        > "!TRIP!\02_sensing\STAGE.md" (
            echo # Stage 02: Local Edge Sensing
            echo **Network Entitlement:** ZERO NETWORK
            echo **Tooling:** Local ONNX / YOLOv8 detector
            echo **Output:** `raw_events/` JSON detections
        )
    )

    if not exist "!TRIP!\03_sanitization\STAGE.md" (
        > "!TRIP!\03_sanitization\STAGE.md" (
            echo # Stage 03: GDPR Sanitization ^& Delta Encoding
            echo **Network Entitlement:** ZERO NETWORK
            echo **Tooling:** `_tools/scrub_and_encode.py`
            echo **Output:** Anonymized ~200B OpenLR-style JSON deltas in `clean_deltas/`
        )
    )

    if not exist "!TRIP!\04_edge_decision\STAGE.md" (
        > "!TRIP!\04_edge_decision\STAGE.md" (
            echo # Stage 04: Offline Edge Decision ^(Fast Loop^)
            echo **Network Entitlement:** ZERO NETWORK ^(Enforced by Kill-Switch^)
            echo **Model:** Local Ollama SLM ^(`qwen2.5:3b` or `phi-3.5`^)
            echo **SLA:** ^< 200 ms TTFT
            echo **Output:** `reroutes/trip_ev_reroute.md`
        )
    )

    if not exist "!TRIP!\05_verification\STAGE.md" (
        > "!TRIP!\05_verification\STAGE.md" (
            echo # Stage 05: Verification ^(Fast Loop^)
            echo **Network Entitlement:** ZERO NETWORK
            echo **Tooling:** `_tools/validate_delta.py`
            echo **Output:** `validation_report.md`
        )
    )
    if not exist "!TRIP!\05_verification\validation_report.md" (
        > "!TRIP!\05_verification\validation_report.md" (
            echo # Validation Report — %%C
            echo - Status: Not yet run
        )
    )

    if not exist "!TRIP!\06_cloud_sync\STAGE.md" (
        > "!TRIP!\06_cloud_sync\STAGE.md" (
            echo # Stage 06: Cloud Sync Outbox ^(Slow Sync Loop^)
            echo **Network Entitlement:** RECONNECT ONLY
            echo **Rule:** Push only verified ~200B JSON deltas from `outbox/`; NEVER raw video/images.
        )
    )
)

echo.
echo ============================================================================
echo   Done! Scaffolded directly inside %ROOT%
echo ============================================================================
pause