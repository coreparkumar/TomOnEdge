"""Deterministic corridor GeoJSON generator for Orbis-Edge Lite (01_sync).

Defaults to offline-safe synthetic fixtures explicitly labeled `synthetic: true`.
Live TomTom API ingestion is intentionally blocked until developer terms and
retention rights are verified (PRD.md FR-07).
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_synthetic_geojson(corridor: str) -> Dict[str, Any]:
    """Convert the synthetic Pune corridor graph fixture into a GeoJSON FeatureCollection."""
    if corridor != "pune-hinjewadi-to-kothrud":
        raise ValueError(
            f"No synthetic topology fixture configured for corridor '{corridor}'. "
            "Madrid is deferred to P1 after P0 gates pass."
        )

    from _synthetic_fixture import make_synthetic_pune_fixture

    graph = make_synthetic_pune_fixture()
    ts = _utc_now()
    features: List[Dict[str, Any]] = []

    for node in graph.nodes.values():
        features.append(
            {
                "type": "Feature",
                "id": f"node:{node.id}",
                "geometry": {"type": "Point", "coordinates": [node.lon, node.lat]},
                "properties": {
                    "kind": "node",
                    "node_id": node.id,
                    "synthetic": True,
                    "source": graph.source,
                    "license_decision": "synthetic_only",
                    "retention_rule": "session",
                    "timestamp": ts,
                },
            }
        )

    for key, edge in graph.edges.items():
        features.append(
            {
                "type": "Feature",
                "id": f"edge:{key}",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [edge.source.lon, edge.source.lat],
                        [edge.target.lon, edge.target.lat],
                    ],
                },
                "properties": {
                    "kind": "road_segment",
                    "edge_id": key,
                    "source_node": edge.source.id,
                    "target_node": edge.target.id,
                    "distance_km": edge.distance_km,
                    "cost_time_s": edge.cost_time_s,
                    "toll": edge.toll,
                    "restriction": edge.restriction.name,
                    "connector": edge.connector.name if edge.connector else None,
                    "synthetic": True,
                    "source": graph.source,
                    "license_decision": "synthetic_only",
                    "retention_rule": "session",
                    "timestamp": ts,
                },
            }
        )

    for node_id, charger in graph.chargers.items():
        node = graph.nodes[node_id]
        features.append(
            {
                "type": "Feature",
                "id": f"charger:{node_id}",
                "geometry": {"type": "Point", "coordinates": [node.lon, node.lat]},
                "properties": {
                    "kind": "charger",
                    "node_id": node_id,
                    "connector": charger.connector.name,
                    "max_kw": charger.max_kw,
                    "synthetic": True,
                    "source": graph.source,
                    "license_decision": "synthetic_only",
                    "retention_rule": "session",
                    "timestamp": ts,
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "corridor": corridor,
        "synthetic": True,
        "fixture_version": graph.fixture_version,
        "license_decision": "synthetic_only",
        "retention_rule": "session",
        "generated_utc": ts,
        "features": features,
    }


def sync_corridor(corridor: str, *, source: str = "synthetic") -> Path:
    """Write normalized corridor GeoJSON to trips/<corridor>/01_sync/cached_corridor.geojson."""
    if source != "synthetic":
        raise RuntimeError(
            "Live corridor sync is disabled until TomTom developer terms and "
            "cache/render/retention rights are confirmed (PRD.md FR-07)."
        )

    out_path = REPO_ROOT / "trips" / corridor / "01_sync" / "cached_corridor.geojson"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    geojson = build_synthetic_geojson(corridor)
    out_path.write_text(json.dumps(geojson, indent=2) + "\n", encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync corridor GeoJSON (offline synthetic by default).")
    parser.add_argument("--corridor", default="pune-hinjewadi-to-kothrud", help="Corridor directory name")
    parser.add_argument("--source", choices=("synthetic", "live"), default="synthetic", help="Data source mode")
    args = parser.parse_args()

    out_path = sync_corridor(args.corridor, source=args.source)
    print(f"Wrote {out_path} (source={args.source})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
