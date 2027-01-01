"""Deterministic validator for sanitized deltas (05_verification).

Validates JSON schema, coordinate bounds, confidence range, absence of forbidden
PII/raw-image fields, provenance flag, and byte budget (<= 500 B hard cap;
<= 250 B noted as P1 target). Writes `validation_report.md` whose first line is
`pass` or `fail: <why>`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
MAX_DELTA_BYTES = 500
TARGET_DELTA_BYTES = 250

REQUIRED_KEYS = {"schema", "loc_fmt", "corridor", "type", "lat", "lon", "conf", "ts", "synthetic"}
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


def validate_delta(delta: Dict[str, Any], *, raw_bytes: int | None = None) -> Tuple[bool, List[str]]:
    """Validate a single sanitized delta dict. Returns (passed, reasons)."""
    errors: List[str] = []

    if not isinstance(delta, dict):
        return False, ["delta must be a JSON object"]

    missing = sorted(REQUIRED_KEYS - delta.keys())
    if missing:
        errors.append(f"missing required keys: {missing}")

    leaked = sorted(FORBIDDEN_KEYS.intersection(delta.keys()))
    if leaked:
        errors.append(f"forbidden PII/raw-media keys present: {leaked}")

    lat = delta.get("lat")
    lon = delta.get("lon")
    if not isinstance(lat, (int, float)) or not (-90.0 <= lat <= 90.0):
        errors.append(f"invalid latitude: {lat}")
    if not isinstance(lon, (int, float)) or not (-180.0 <= lon <= 180.0):
        errors.append(f"invalid longitude: {lon}")

    conf = delta.get("conf")
    if not isinstance(conf, (int, float)) or not (0.0 <= conf <= 1.0):
        errors.append(f"invalid confidence: {conf}")

    if "synthetic" in delta and not isinstance(delta["synthetic"], bool):
        errors.append("synthetic must be boolean")

    byte_size = (
        raw_bytes
        if raw_bytes is not None
        else len(json.dumps(delta, separators=(",", ":"), ensure_ascii=True).encode("utf-8"))
    )
    if byte_size <= 0 or byte_size > MAX_DELTA_BYTES:
        errors.append(f"byte budget exceeded: {byte_size} B (max {MAX_DELTA_BYTES} B)")

    return len(errors) == 0, errors


def validate_corridor(corridor: str, *, report_path: Path | None = None) -> Tuple[bool, str]:
    """Validate all JSON deltas under clean_deltas/ and write validation_report.md."""
    corridor_dir = REPO_ROOT / "trips" / corridor
    deltas_dir = corridor_dir / "03_sanitization" / "clean_deltas"
    out_report = report_path or (corridor_dir / "05_verification" / "validation_report.md")
    out_report.parent.mkdir(parents=True, exist_ok=True)

    delta_files = sorted(deltas_dir.glob("*.json")) if deltas_dir.exists() else []
    details: List[str] = []
    failures: List[str] = []

    if not delta_files:
        summary = "pass"
        details.append("- 0 sanitized delta files present (P1 sensing/sanitization deferred)")
    else:
        for df in delta_files:
            raw = df.read_bytes()
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                msg = f"{df.name}: invalid JSON ({exc})"
                failures.append(msg)
                details.append(f"- FAIL {msg}")
                continue
            ok, errs = validate_delta(payload, raw_bytes=len(raw))
            if ok:
                note = " (meets P1 <=250 B target)" if len(raw) <= TARGET_DELTA_BYTES else " (within 500 B cap)"
                details.append(f"- PASS {df.name}: {len(raw)} B{note}")
            else:
                msg = f"{df.name}: {'; '.join(errs)}"
                failures.append(msg)
                details.append(f"- FAIL {msg}")
        summary = "pass" if not failures else f"fail: {'; '.join(failures)}"

    lines = [
        summary,
        "",
        f"# Validation Report - {corridor}",
        f"- Files checked: {len(delta_files)}",
        f"- Max delta cap: {MAX_DELTA_BYTES} B (P1 target: {TARGET_DELTA_BYTES} B)",
        "",
        *details,
        "",
    ]
    out_report.write_text("\n".join(lines), encoding="utf-8")
    return len(failures) == 0, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate sanitized deltas and write validation_report.md.")
    parser.add_argument("--corridor", default="pune-hinjewadi-to-kothrud", help="Corridor directory name")
    args = parser.parse_args()

    ok, summary = validate_corridor(args.corridor)
    print(summary)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
