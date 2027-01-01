"""Deterministic CATALOG.md manifest generator for Orbis-Edge Lite corridors.

Scans stage artifact directories for a corridor and records exact UTC timestamp,
byte size, SHA-256[:16] checksum, and stage status without LLM involvement.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path
from typing import List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _count_geojson_features(path: Path) -> int:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return len(data.get("features", []))
    except (OSError, json.JSONDecodeError):
        return 0


def _dir_stats(directory: Path) -> Tuple[int, int]:
    if not directory.exists():
        return 0, 0
    files = [f for f in directory.iterdir() if f.is_file()]
    return len(files), sum(f.stat().st_size for f in files)


def build_catalog(corridor: str, *, write: bool = True) -> str:
    """Generate deterministic Markdown CATALOG content for a corridor."""
    corridor_dir = REPO_ROOT / "trips" / corridor
    if not corridor_dir.exists():
        raise FileNotFoundError(f"Corridor directory not found: {corridor_dir}")

    now = _utc_now()
    rows: List[str] = []

    # 01_sync
    geojson = corridor_dir / "01_sync" / "cached_corridor.geojson"
    if geojson.exists():
        feats = _count_geojson_features(geojson)
        status = "fixture" if feats > 0 else "placeholder"
        detail = f"{feats} features, {geojson.stat().st_size} B"
        chk = f"`{_sha16(geojson)}`"
        val = "PASS (synthetic GeoJSON)" if feats > 0 else "PENDING (0 features)"
    else:
        status, detail, chk, val = "missing", "-", "-", "FAIL"
    rows.append(f"| 01_sync | {status} | `cached_corridor.geojson` ({detail}) | {now} | {chk} | {val} |")

    # 02_sensing
    raw_count, raw_bytes = _dir_stats(corridor_dir / "02_sensing" / "raw_events")
    rows.append(
        f"| 02_sensing | {'deferred P1' if raw_count == 0 else 'present'} | "
        f"`raw_events/` ({raw_count} files, {raw_bytes} B) | {now} | - | - |"
    )

    # 03_sanitization
    delta_count, delta_bytes = _dir_stats(corridor_dir / "03_sanitization" / "clean_deltas")
    rows.append(
        f"| 03_sanitization | {'deferred P1' if delta_count == 0 else 'present'} | "
        f"`clean_deltas/` ({delta_count} files, {delta_bytes} B) | {now} | - | - |"
    )

    # 04_edge_decision
    reroute_count, reroute_bytes = _dir_stats(corridor_dir / "04_edge_decision" / "reroutes")
    fixture_path = REPO_ROOT / "_synthetic_fixture.py"
    fx_chk = f"`{_sha16(fixture_path)}`" if fixture_path.exists() else "-"
    rows.append(
        f"| 04_edge_decision | deterministic API | "
        f"`_synthetic_fixture.py` + `reroutes/` ({reroute_count} files, {reroute_bytes} B) | {now} | {fx_chk} | "
        f"See `test_fixture.py` / `test_app.py` |"
    )

    # 05_verification
    report = corridor_dir / "05_verification" / "validation_report.md"
    if report.exists():
        first_line = report.read_text(encoding="utf-8").splitlines()[0].strip() if report.stat().st_size > 0 else "empty"
        rows.append(
            f"| 05_verification | {'PASS' if first_line == 'pass' else 'check'} | "
            f"`validation_report.md` ({report.stat().st_size} B) | {now} | `{_sha16(report)}` | `{first_line}` |"
        )
    else:
        rows.append(f"| 05_verification | pending | - | {now} | - | - |")

    # 06_cloud_sync
    outbox_count, outbox_bytes = _dir_stats(corridor_dir / "06_cloud_sync" / "outbox")
    rows.append(
        f"| 06_cloud_sync | {'deferred P1' if outbox_count == 0 else 'queued'} | "
        f"`outbox/` ({outbox_count} files, {outbox_bytes} B) | {now} | - | - |"
    )

    content = "\n".join([
        f"# {corridor} | CATALOG",
        "",
        f"Generated deterministically by `_shared/scripts/build_catalog.py` at `{now}`.",
        "License default: `synthetic_only` until third-party terms are verified. API key env var: `TOMTOM_API_KEY` (never logged).",
        "",
        "| Stage | Status | Output | Updated UTC | Checksum | Validation |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
    ])

    if write:
        (corridor_dir / "CATALOG.md").write_text(content, encoding="utf-8")
    return content


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic CATALOG.md for a corridor.")
    parser.add_argument("--corridor", default="pune-hinjewadi-to-kothrud", help="Corridor directory name")
    args = parser.parse_args()

    build_catalog(args.corridor, write=True)
    print(f"Updated trips/{args.corridor}/CATALOG.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
