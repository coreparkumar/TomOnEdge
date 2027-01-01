"""Intent adapter for Orbis-Edge Lite P0 with file-configurable rules and live Ollama.

Reads intent definitions and keyword rules from `00_vehicle_context/intents.json`
with automatic hot-reload when the file changes on disk. Optional local Ollama
inference (strictly localhost-only, schema-validated, zero external egress) maps
natural text to an allowlisted intent id and `allow_toll` flag only. Falls back
deterministically on disabled flag, timeout, error, or invalid output.

Per PRD.md FR-03, the model never produces route geometry or bypasses validation.
"""

from __future__ import annotations

import json
import os
import threading
import time as _time
import urllib.parse
import urllib.request
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, model_validator

from _synthetic_fixture import make_synthetic_pune_fixture

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_INTENTS_PATH = REPO_ROOT / "00_vehicle_context" / "intents.json"

AllowedAction = Literal["route", "battery_info", "none"]


class Intent(Enum):
    """Built-in baseline intents."""

    FIND_ROUTE = "find_route"
    FIND_CHARGER = "find_charger"
    CHECK_BATTERY = "check_battery"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Configurable intent file schema (hot-reloaded on mtime/size change)
# ---------------------------------------------------------------------------


class IntentRule(BaseModel):
    """Single declarative intent rule loaded from intents.json."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    description: str = Field("", description="Human/LLM-readable purpose")
    keywords: List[str] = Field(default_factory=list, description="Case-insensitive match phrases")
    action: AllowedAction = Field("route", description="Deterministic backend handler")

    model_config = {"extra": "forbid"}


class IntentConstraintsConfig(BaseModel):
    """Modifier keywords mapped to deterministic routing flags."""

    avoid_toll_keywords: List[str] = Field(default_factory=lambda: ["toll-free", "no toll"])

    model_config = {"extra": "forbid"}


class OllamaToggleConfig(BaseModel):
    """Optional local Ollama configuration (disabled by default in intents.json)."""

    enabled: bool = False
    timeout_seconds: float = Field(5.0, gt=0.0, le=30.0)
    keep_alive: str = "5m"
    prompt_note: str = "Extract only an allowlisted intent id and allow_toll boolean."

    model_config = {"extra": "forbid"}


class IntentConfig(BaseModel):
    """Root schema for 00_vehicle_context/intents.json."""

    version: str = "1.0"
    default_intent: str = "unknown"
    intents: List[IntentRule] = Field(default_factory=list)
    constraints: IntentConstraintsConfig = Field(default_factory=IntentConstraintsConfig)
    ollama: OllamaToggleConfig = Field(default_factory=OllamaToggleConfig)

    model_config = {"extra": "forbid"}

    def allowlisted_ids(self) -> List[str]:
        ids = [r.id for r in self.intents]
        if self.default_intent not in ids:
            ids.append(self.default_intent)
        return ids

    def action_for(self, intent_id: str) -> AllowedAction:
        for rule in self.intents:
            if rule.id == intent_id:
                return rule.action
        return "none"


class OllamaIntentOutput(BaseModel):
    """Strict schema for raw LLM output — no extra keys, no route geometry."""

    intent: str = Field(..., min_length=1)
    allow_toll: bool = Field(True)

    model_config = {"extra": "forbid"}


def _builtin_default_config() -> IntentConfig:
    return IntentConfig(
        version="builtin-default",
        default_intent="unknown",
        intents=[
            IntentRule(id="find_charger", description="Find reachable charger", keywords=["charge", "charger"], action="route"),
            IntentRule(id="find_route", description="Find corridor route", keywords=["route", "path"], action="route"),
            IntentRule(id="check_battery", description="Check battery/range", keywords=["battery", "range"], action="battery_info"),
        ],
        constraints=IntentConstraintsConfig(avoid_toll_keywords=["toll-free", "no toll"]),
    )


_config_lock = threading.Lock()
_config_cache: Dict[str, Tuple[Tuple[int, int], IntentConfig, Optional[str]]] = {}


def is_localhost_url(url: str) -> bool:
    """Allow only loopback addresses to enforce OFFLINE_EDGE zero external egress."""
    parsed = urllib.parse.urlparse(url)
    return parsed.hostname in ("127.0.0.1", "localhost", "::1")


def load_intent_config(path: Optional[Path] = None) -> Tuple[IntentConfig, str, Optional[str]]:
    """Load and cache `intents.json`, auto-reloading when mtime or size changes."""
    target = Path(path) if path is not None else DEFAULT_INTENTS_PATH
    cache_key = str(target.resolve())

    if not target.exists():
        return _builtin_default_config(), "builtin_fallback", f"config file not found: {target.name}"

    try:
        stat = target.stat()
        sig = (stat.st_mtime_ns, stat.st_size)
    except OSError as exc:
        return _builtin_default_config(), "builtin_fallback", f"stat error: {exc}"

    with _config_lock:
        cached = _config_cache.get(cache_key)
        if cached is not None and cached[0] == sig:
            return cached[1], ("builtin_fallback" if cached[2] else "file"), cached[2]

        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            cfg = IntentConfig(**raw)
            _config_cache[cache_key] = (sig, cfg, None)
            return cfg, "file", None
        except Exception as exc:
            fallback = _builtin_default_config()
            err = f"invalid intents config ({exc}); using builtin fallback"
            _config_cache[cache_key] = (sig, fallback, err)
            return fallback, "builtin_fallback", err


def classify_intent(text: str, *, config_path: Optional[Path] = None) -> Dict[str, Any]:
    """Classify user text deterministically using active (hot-reloaded) intents.json rules."""
    cfg, source, error = load_intent_config(config_path)
    text_lower = text.lower()

    matched_intent = cfg.default_intent
    matched_action: AllowedAction = "none"
    for rule in cfg.intents:
        if any(kw.lower() in text_lower for kw in rule.keywords if kw.strip()):
            matched_intent = rule.id
            matched_action = rule.action
            break

    allow_toll = not any(
        kw.lower() in text_lower for kw in cfg.constraints.avoid_toll_keywords if kw.strip()
    )

    return {
        "intent": matched_intent,
        "action": matched_action,
        "allow_toll": allow_toll,
        "config_source": source,
        "config_version": cfg.version,
        "config_error": error,
    }


def _build_ollama_messages(text: str, cfg: IntentConfig) -> List[Dict[str, str]]:
    """Build a minimal, context-isolated prompt containing only intent schema + user text."""
    intent_lines = "\n".join(
        f'- "{r.id}": {r.description or r.id}' for r in cfg.intents
    )
    allowed_csv = ", ".join(f'"{i}"' for i in cfg.allowlisted_ids())
    toll_examples = ", ".join(cfg.constraints.avoid_toll_keywords[:5])

    system_prompt = (
        "You are a strict EV navigation intent classifier. "
        f"{cfg.ollama.prompt_note}\n"
        f"Allowed intent ids: [{allowed_csv}].\n"
        f"Intent definitions:\n{intent_lines}\n"
        f'- "{cfg.default_intent}": Use when none of the above match.\n'
        f"Set allow_toll=false if user requests avoiding tolls (e.g. {toll_examples}); otherwise true.\n"
        'Respond ONLY with a JSON object matching exactly: {"intent": "<id>", "allow_toll": <true|false>}.'
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text},
    ]
    if "device_map.json" in json.dumps(messages):
        raise RuntimeError("Context isolation violation: device_map.json referenced in prompt")
    return messages


def _call_ollama_streaming(
    *,
    ollama_url: str,
    model: str,
    messages: List[Dict[str, str]],
    timeout_s: float,
    keep_alive: str,
) -> Tuple[str, float, float]:
    """Call localhost Ollama /api/chat with NDJSON streaming to measure real TTFT and total time."""
    temperature = 0.0
    try:
        temperature = float(os.getenv("OLLAMA_TEMPERATURE", "0.0"))
    except ValueError:
        temperature = 0.0

    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "stream": True,
            "format": "json",
            "keep_alive": keep_alive,
            "options": {"temperature": temperature},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{ollama_url.rstrip('/')}/api/chat",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    started = _time.perf_counter()
    first_token_at: Optional[float] = None
    chunks: List[str] = []

    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8").strip()
            if not line:
                continue
            event = json.loads(line)
            content = event.get("message", {}).get("content", "")
            if content:
                if first_token_at is None:
                    first_token_at = _time.perf_counter()
                chunks.append(content)
            if event.get("done"):
                break

    ended = _time.perf_counter()
    ttft_ms = round(((first_token_at or ended) - started) * 1000, 2)
    total_ms = round((ended - started) * 1000, 2)
    return "".join(chunks), ttft_ms, total_ms


def parse_intent_with_ollama(
    text: str,
    *,
    config_path: Optional[Path] = None,
    ollama_url: Optional[str] = None,
    model: Optional[str] = None,
    force_ollama: bool = False,
    timeout: Optional[float] = None,
) -> Dict[str, Any]:
    """Parse intent with optional localhost Ollama, falling back deterministically on any issue."""
    cfg, source, error = load_intent_config(config_path)
    baseline = classify_intent(text, config_path=config_path)
    eff_url = ollama_url or os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    eff_model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    eff_timeout = timeout if timeout is not None else cfg.ollama.timeout_seconds

    def _fallback(reason: str, ttft_ms: float = 0.0, total_ms: float = 0.0) -> Dict[str, Any]:
        return {
            **baseline,
            "execution_mode": "deterministic_fallback",
            "model": eff_model,
            "fallback_reason": reason,
            "ttft_ms": ttft_ms,
            "total_ms": total_ms,
        }

    if not force_ollama and not cfg.ollama.enabled:
        return _fallback("ollama_disabled_in_intents_json")

    if not is_localhost_url(eff_url):
        return _fallback("non_localhost_ollama_url_blocked")

    try:
        messages = _build_ollama_messages(text, cfg)
        raw_content, ttft_ms, total_ms = _call_ollama_streaming(
            ollama_url=eff_url,
            model=eff_model,
            messages=messages,
            timeout_s=eff_timeout,
            keep_alive=cfg.ollama.keep_alive,
        )
        llm_data = json.loads(raw_content)
        validated = OllamaIntentOutput(**llm_data)
        allowed = set(cfg.allowlisted_ids())
        if validated.intent not in allowed:
            return _fallback(f"disallowed_intent:{validated.intent}", ttft_ms, total_ms)

        return {
            "intent": validated.intent,
            "action": cfg.action_for(validated.intent),
            "allow_toll": validated.allow_toll,
            "config_source": source,
            "config_version": cfg.version,
            "config_error": error,
            "execution_mode": "ollama_local",
            "model": eff_model,
            "fallback_reason": None,
            "ttft_ms": ttft_ms,
            "total_ms": total_ms,
        }
    except Exception as exc:
        return _fallback(f"ollama_error:{type(exc).__name__}:{exc}")


# ---------------------------------------------------------------------------
# Strict validated response schema
# ---------------------------------------------------------------------------


class IntentResponseModel(BaseModel):
    """Strict intent + route payload schema (rejects extra keys)."""

    status: str = Field(..., description="success or failure")
    intent: str = Field(..., description="allowlisted intent id")
    route_nodes: Optional[List[str]] = Field(None, description="node IDs if path found")
    distance_km: Optional[float] = Field(None, description="total route distance in km")
    estimated_kwh: Optional[float] = Field(None, description="estimated energy usage in kWh")
    reserve_pct: Optional[float] = Field(None, description="remaining battery reserve %")
    reason: Optional[str] = Field(None, description="failure reason if status=failure")

    model_config = {"extra": "forbid"}

    @model_validator(mode="after")
    def validate_intent_is_allowlisted(self) -> "IntentResponseModel":
        cfg, _, _ = load_intent_config()
        allowed = set(cfg.allowlisted_ids()) | {e.value for e in Intent}
        if self.intent not in allowed:
            raise ValueError(f"Intent '{self.intent}' is not allowlisted. Allowed: {sorted(allowed)}")
        return self


class IntentResponse(IntentResponseModel):
    """Validated intent response including timing measurements in ms."""

    timing: Dict[str, Any] = Field(default_factory=dict, description="TTFT and total time in ms")


class OllamaIntentAdapter:
    """P0 intent adapter backed by `00_vehicle_context/intents.json` + optional local Ollama."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 5.0,
        simulate_latency: bool = False,
        config_path: Optional[Path] = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.simulate_latency = simulate_latency
        self.config_path = config_path
        self._synthetic_marker = True

    def parse(
        self,
        text: str,
        *,
        soc_pct: float = 78.0,
        allow_toll: Optional[bool] = None,
        timeout: Optional[float] = None,
        force_ollama: bool = False,
    ) -> IntentResponse:
        """Parse intent (optional live Ollama + deterministic fallback) and evaluate route feasibility."""
        started = _time.perf_counter()
        eff_timeout = timeout if timeout is not None else self.timeout_seconds

        if self.simulate_latency:
            _time.sleep(min(0.05, eff_timeout))

        parsed = parse_intent_with_ollama(
            text,
            config_path=self.config_path,
            force_ollama=force_ollama,
            timeout=eff_timeout,
        )
        use_toll = allow_toll if allow_toll is not None else parsed["allow_toll"]

        graph = make_synthetic_pune_fixture()
        path = graph.shortest_path("HI", "KA", allow_toll=use_toll)

        route_nodes: Optional[List[str]] = None
        distance_km: Optional[float] = None
        estimated_kwh: Optional[float] = None
        reserve_pct: Optional[float] = None
        status = "failure"
        reason: Optional[str] = "no_toll_free_path" if not use_toll else "no_path_available"

        if path is not None:
            dist = graph.path_distance_km(path)
            if dist is not None:
                est_kwh = round(dist * graph.energy_consumption_kwh_per_km, 2)
                rem_pct = round(soc_pct - (est_kwh / graph.battery_capacity_kwh * 100.0), 1)
                feasible, fail_reason = graph.check_path_feasibility(path, soc_pct=soc_pct)
                route_nodes = path
                distance_km = round(dist, 2)
                estimated_kwh = est_kwh
                reserve_pct = rem_pct
                status = "success" if feasible else "failure"
                reason = fail_reason

        candidate = {
            "status": status,
            "intent": parsed["intent"],
            "route_nodes": route_nodes,
            "distance_km": distance_km,
            "estimated_kwh": estimated_kwh,
            "reserve_pct": reserve_pct,
            "reason": reason,
        }
        validated = IntentResponseModel(**candidate)
        total_ms = round((_time.perf_counter() - started) * 1000, 2)

        return IntentResponse(
            **validated.model_dump(),
            timing={
                "ttft_ms": parsed["ttft_ms"] or total_ms,
                "total_ms": total_ms,
                "execution_mode": parsed["execution_mode"],
                "fallback_reason": parsed["fallback_reason"],
            },
        )

    def with_timeout(
        self,
        func: Callable[[], IntentResponse],
        timeout: Optional[float] = None,
    ) -> Tuple[IntentResponse, bool]:
        """Execute `func` with a hard timeout; return a safe failure IntentResponse on timeout."""
        eff_timeout = timeout if timeout is not None else self.timeout_seconds
        result_holder: List[Optional[IntentResponse]] = [None]
        error_holder: List[Optional[str]] = [None]

        def _runner() -> None:
            try:
                result_holder[0] = func()
            except Exception as exc:
                error_holder[0] = str(exc)

        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        thread.join(timeout=eff_timeout)

        if thread.is_alive():
            return (
                IntentResponse(
                    status="failure",
                    intent=Intent.UNKNOWN.value,
                    reason="intent_timeout",
                    timing={"ttft_ms": 0.0, "total_ms": round(eff_timeout * 1000, 2), "timed_out": True},
                ),
                True,
            )

        if error_holder[0] is not None or result_holder[0] is None:
            return (
                IntentResponse(
                    status="failure",
                    intent=Intent.UNKNOWN.value,
                    reason=f"intent_error: {error_holder[0] or 'empty_result'}",
                    timing={"ttft_ms": 0.0, "total_ms": 0.0},
                ),
                False,
            )

        return result_holder[0], False

    def status(self) -> Dict[str, Any]:
        """Return adapter diagnostics including active intent config info."""
        cfg, source, error = load_intent_config(self.config_path)
        return {
            "timeout_seconds": self.timeout_seconds,
            "simulate_latency": self.simulate_latency,
            "schema_valid": error is None,
            "config_source": source,
            "config_version": cfg.version,
            "config_error": error,
            "ollama_enabled": cfg.ollama.enabled,
            "allowlisted_intents": cfg.allowlisted_ids(),
        }


adapter = OllamaIntentAdapter()

__all__ = [
    "OllamaIntentAdapter",
    "adapter",
    "Intent",
    "IntentRule",
    "IntentConfig",
    "OllamaIntentOutput",
    "IntentResponse",
    "IntentResponseModel",
    "DEFAULT_INTENTS_PATH",
    "is_localhost_url",
    "load_intent_config",
    "classify_intent",
    "parse_intent_with_ollama",
]
