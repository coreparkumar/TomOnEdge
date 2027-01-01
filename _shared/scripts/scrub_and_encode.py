"""Deterministic PII scrubbing and compact JSON delta encoder (03_sanitization).

Strips raw imagery, license plates, faces, emails, phone numbers, and persistent
vehicle/device identifiers. Outputs compact OpenLR-style placeholder JSON
(NOT claimed as spec-validated OpenLR binary encoding per PRD.md §7).
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_KEYS = {
    "raw_image",
    "raw_image_path",
    "image",
    "image_bytes",
    "frame",
    "frame_path",
    "license_plate",
    "plate",
    "face",
    "faces",
    "face_bbox",
    "vin",
    "vehicle_id",
    "device_id",
    "driver_id",
    "email",
    "phone",
    "user_id",
}

ALLOWED_EVENT_TYPES = {
    "pothole",
    "debris",
    "lane_closure",
    "road_closure",
    "flooding",
    "construction",
    "charger_fault",
    "hazard",
}

_PLATE_PATTERN = re.compile(r"\b[A-Z]{2,3}[-\s]?\d{2,4}[A-Z0-9-]*\b", re.IGNORECASE)


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_text(value: str) -> str:
    redacted = _PLATE_PATTERN.sub("[REDACTED]", value)
    return redacted[:48].strip()


def scrub_and_encode(raw_event: Dict[str, Any], *, corridor: str = "pune-hinjewadi-to-kothrud") -> Dict[str, Any]:
    """Scrub PII/raw media fields and return a compact OpenLR-style placeholder delta."""
    if not isinstance(raw_event, dict):
        raise ValueError("raw_event must be a JSON object")

    event_type = str(raw_event.get("event_type", "hazard")).lower().strip()
    if event_type not in ALLOWED_EVENT_TYPES:
        event_type = "hazard"

    lat = raw_event.get("lat")
    lon = raw_event.get("lon")
    if lat is None or lon is None:
        raise ValueError("Missing required coordinates: lat and lon")
    lat_f = round(float(lat), 5)
    lon_f = round(float(lon), 5)
    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        raise ValueError(f"Coordinates out of bounds: lat={lat_f}, lon={lon_f}")

    confidence = round(float(raw_event.get("confidence", 0.0)), 3)
    if not (0.0 <= confidence <= 1.0):
        raise ValueError(f"Confidence out of bounds [0, 1]: {confidence}")

    ts = raw_event.get("ts") or _utc_now()
    note: Optional[str] = None
    if isinstance(raw_event.get("note"), str) and raw_event["note"].strip():
        note = _clean_text(raw_event["note"])

    delta: Dict[str, Any] = {
        "schema": "orbis-delta-v1",
        "loc_fmt": "openlr_style_placeholder",
        "corridor": corridor,
        "type": event_type,
        "lat": lat_f,
        "lon": lon_f,
        "conf": confidence,
        "ts": str(ts),
        "synthetic": bool(raw_event.get("synthetic", True)),
    }
    if note:
        delta["note"] = note

    # Safety assertion: ensure no forbidden key ever survives scrubbing.
    leaked = FORBIDDEN_KEYS.intersection(delta.keys())
    if leaked:
        raise RuntimeError(f"Scrubber leaked forbidden keys: {sorted(leaked)}")
    return delta


def encode_file(input_path: Path, output_path: Path, *, corridor: str) -> int:
    """Scrub a raw event JSON file and write compact JSON delta; return byte size."""
    raw_event = json.loads(input_path.read_text(encoding="utf-8"))
    delta = scrub_and_encode(raw_event, corridor=corridor)
    encoded = json.dumps(delta, separators=(",", ":"), ensure_ascii=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(encoded, encoding="utf-8")
    return len(encoded.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Scrub PII and encode a compact JSON delta.")
    parser.add_argument("--input", required=True, type=Path, help="Input raw event JSON file")
    parser.add_argument("--output", required=True, type=Path, help="Output clean delta JSON file")
    parser.add_argument("--corridor", default="pune-hinjewadi-to-kothrud", help="Corridor directory name")
    args = parser.parse_args()

    size = encode_file(args.input, args.output, corridor=args.corridor)
    print(f"Wrote {args.output} ({size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
