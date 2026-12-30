"""TomTom API adapter for Orbis-Edge Lite P0 online sync.

Provides a fixture-only adapter that records data source, timestamp,
license decision and retention rule. The live adapter is disabled until
credentials and terms are confirmed.

Per PRD.md: "Optional online ingestion: Add an adapter for approved TomTom data
only after current terms and permitted cache/render/retention use are confirmed.
Keep it disabled by default and retain fixture-only operation without credentials."""

from __future__ import annotations

from enum import Enum
import time as _time
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List


# ---------------------------------------------------------------------------
# License / retention decision framework
# ---------------------------------------------------------------------------

class LicenseDecision(Enum):
    """Decision status for TomTom data rights."""
    APPROVED = "approved"       # Terms confirmed, can cache/render/retain
    PENDING = "pending"         # Awaiting confirmation from legal/ops
    DECLINED = "declined"       # Cannot use TomTom data
    SYNTHETIC_ONLY = "synthetic_only"  # Default until verified


class RetentionRule(Enum):
    """How long cached TomTom data may be retained."""
    SESSION = "session"         # Only for this run
    ONE_HOUR = "1h"             # Max 1 hour cache
    ONE_DAY = "1d"              # Max 24 hour cache
    NEVER = "never"             # No persistent cache


# Default until verified via terms review
DEFAULT_LICENSE = LicenseDecision.SYNTHETIC_ONLY
DEFAULT_RETENTION = RetentionRule.SESSION

# TomTom API key configuration
DEFAULT_API_KEY_NAME = "orbis-edge-dev"


# ---------------------------------------------------------------------------
# Fixture-only adapter (no external network calls)
# ---------------------------------------------------------------------------

class TomTomFixtureAdapter:
    """Fixture-only TomTom API adapter for P0 research.

    This adapter does NOT make external network calls by default. It provides:
    - Synthetic fixture data that mimics TomTom road data format
    - License/retention tracking for when real terms are confirmed
    - API key configuration for when live ingestion is enabled
    - A placeholder for when credentials are confirmed

    Per PRD.md FR-07: "Optional online ingestion: Add an adapter for approved
    TomTom data only after current terms and permitted cache/render/retention
    use are confirmed. Keep it disabled by default and retain fixture-only
    operation without credentials."

    The api_key_name parameter stores the configured key name ("orbis-edge-dev")
    for when live ingestion is enabled. Until then, all operations use synthetic
    fixtures and LicenseDecision.SYNTHETIC_ONLY.
    """

    def __init__(
        self,
        license_decision: LicenseDecision = DEFAULT_LICENSE,
        retention_rule: RetentionRule = DEFAULT_RETENTION,
        api_key_name: str = DEFAULT_API_KEY_NAME,
    ):
        self.license_decision = license_decision
        self.retention_rule = retention_rule
        self.api_key_name = api_key_name
        self._cache: Dict[str, Any] = {}
        self._source_timestamp: Optional[float] = None

    # -------------------------------------------------------------------
    # Fixture data: synthetic TomTom-like road records
    # -------------------------------------------------------------------

    def synthetic_fixtures(self) -> List[Dict[str, Any]]:
        """Return synthetic TomTom-like road records for P0 research.

        These fixtures are explicitly marked synthetic and contain the
        minimal data needed for graph construction: nodes, edges, costs,
        restrictions, connector compatibility, and provenance.

        Returns:
            List of synthetic road record dictionaries.
        """
        import json

        now = _time.time()

        fixtures = [
            {
                "source": "tomtom_fixture_synthetic",
                "kind": "road_segment",
                "fixture_id": "seg_HI_IC1",
                "timestamp": now,
                "license_decision": self.license_decision.value,
                "retention_rule": self.retention_rule.value,
                "data": {
                    "node_a": "HI",
                    "node_b": "IC1",
                    "distance_km": 4.5,
                    "free_flow_speed_kph": 50.0,
                    "toll": False,
                    "restrictions": [],
                    "connectors": ["CCS"],
                    "metadata": {
                        "synthetic": True,
                        "purpose": "P0 corridor research demo",
                        "terms_verified": False,
                        "api_key_name": self.api_key_name,
                    },
                },
            },
            {
                "source": "tomtom_fixture_synthetic",
                "kind": "road_segment",
                "fixture_id": "seg_IC1_IC2",
                "timestamp": now,
                "license_decision": self.license_decision.value,
                "retention_rule": self.retention_rule.value,
                "data": {
                    "node_a": "IC1",
                    "node_b": "IC2",
                    "distance_km": 3.2,
                    "free_flow_speed_kph": 60.0,
                    "toll": True,
                    "restrictions": ["TOLL"],
                    "connectors": ["CCS"],
                    "metadata": {
                        "synthetic": True,
                        "purpose": "P0 corridor research demo",
                        "terms_verified": False,
                        "api_key_name": self.api_key_name,
                    },
                },
            },
            {
                "source": "tomtom_fixture_synthetic",
                "kind": "road_segment",
                "fixture_id": "seg_IC2_KA",
                "timestamp": now,
                "license_decision": self.license_decision.value,
                "retention_rule": self.retention_rule.value,
                "data": {
                    "node_a": "IC2",
                    "node_b": "KA",
                    "distance_km": 5.1,
                    "free_flow_speed_kph": 55.0,
                    "toll": False,
                    "restrictions": [],
                    "connectors": ["CCS"],
                    "metadata": {
                        "synthetic": True,
                        "purpose": "P0 corridor research demo",
                        "terms_verified": False,
                        "api_key_name": self.api_key_name,
                    },
                },
            },
        ]

        self._cache["last_fixture_load"] = now
        self._source_timestamp = now
        return fixtures

    # -------------------------------------------------------------------
    # License / retention management
    # -------------------------------------------------------------------

    def set_license_decision(self, decision: LicenseDecision, rule: RetentionRule) -> None:
        """Update license/retention after terms confirmation.

        Call this only after legal/ops confirmation of TomTom developer terms,
        permitted cache/render/retention use cases, and any required attributions.

        Args:
            decision: LicenseDecision value (APPROVED, PENDING, DECLINED)
            rule: RetentionRule value for how long to cache data
        """
        self.license_decision = decision
        self.retention_rule = rule
        # Invalidate any previously cached data when terms change
        self._cache.clear()
        self._source_timestamp = None

    def license_status(self) -> Dict[str, str]:
        """Return current license/retention status for CATALOG.md recording."""
        return {
            "license": self.license_decision.value,
            "retention": self.retention_rule.value,
            "api_key_name": self.api_key_name,
            "last_verified": _time.time(),
        }

    # -------------------------------------------------------------------
    # Data source tracking (for audit/compliance)
    # -------------------------------------------------------------------

    def record_source(self, fixture_id: str, data: Dict[str, Any]) -> None:
        """Record the source and retention decision for a fixture.

        This is the audit trail entry that would be written to CATALOG.md
        when a real TomTom record is ingested (pending terms confirmation).

        Args:
            fixture_id: The identifier of the fixture record
            data: The synthetic/fixture data that was loaded
        """
        if "source_records" not in self._cache:
            self._cache["source_records"] = {}

        self._cache["source_records"][fixture_id] = {
            "timestamp": _time.time(),
            "license_decision": self.license_decision.value,
            "retention_rule": self.retention_rule.value,
            "synthetic": data.get("metadata", {}).get("synthetic", False),
            "terms_verified": data.get("metadata", {}).get("terms_verified", False),
            "api_key_name": self.api_key_name,
        }

    # -------------------------------------------------------------------
    # Live TomTom API methods (enabled when license is APPROVED)
    # ---------------------------------------------------------------------------

    def fetch_road_data(self, *args, **kwargs):
        """Live TomTom API fetch.

        Can be called only when license_decision is APPROVED and terms are
        confirmed. Before that, raises RuntimeError.

        Use synthetic_fixtures() for all P0 research needs until the license
        is explicitly set to APPROVED.

        Args:
            *args: Positional arguments for the TomTom API.
            **kwargs: Keyword arguments for the TomTom API.

        Returns:
            TomTom API response data.

        Raises:
            RuntimeError: If license_decision is not APPROVED.
        """
        if self.license_decision != LicenseDecision.APPROVED:
            raise RuntimeError(
                f"Live TomTom API fetch disabled until license is APPROVED. "
                f"Current license: {self.license_decision.value}. "
                f"Use synthetic_fixtures() for P0 research, or call "
                f"set_license_decision(LicenseDecision.APPROVED) after "
                f"terms and permitted cache/render/retention use cases are confirmed. "
                f"API key configured: {self.api_key_name}"
            )
        # Placeholder: actual API call would happen here
        # For now, return synthetic fixtures even when approved
        return self.synthetic_fixtures()

    def update_cache(self, *args, **kwargs):
        """Live cache update.

        Can be called only when license_decision is APPROVED and terms are
        confirmed. Before that, raises RuntimeError.

        Args:
            *args: Positional arguments for cache update.
            **kwargs: Keyword arguments for cache update.

        Raises:
            RuntimeError: If license_decision is not APPROVED.
        """
        if self.license_decision != LicenseDecision.APPROVED:
            raise RuntimeError(
                f"Live cache update disabled until license is APPROVED. "
                f"Current license: {self.license_decision.value}. "
                f"Use synthetic_fixtures() for P0 research, or call "
                f"set_license_decision(LicenseDecision.APPROVED) after "
                f"terms and permitted cache/render/retention use cases are confirmed. "
                f"API key configured: {self.api_key_name}"
            )
        # Placeholder: actual cache update would happen here
        self._cache["last_cache_update"] = _time.time()
        self._cache["cache_update_api_key"] = self.api_key_name


# ---------------------------------------------------------------------------
# Module-level convenience instance (default: synthetic-only, session retention)
# ---------------------------------------------------------------------------

# Module-level instance (created after class definition)
tom_tom_adapter = TomTomFixtureAdapter()

# Explicit synthetic marker for audit/tracing

# Module-level instance (created after class definition)
tom_tom_adapter = TomTomFixtureAdapter()

# ---------------------------------------------------------------------------
# Module-level exports
# ---------------------------------------------------------------------------

__all__ = [
    "LicenseDecision",
    "RetentionRule",
    "TomTomFixtureAdapter",
    "tom_tom_adapter",
    "DEFAULT_LICENSE",
    "DEFAULT_RETENTION",
    "DEFAULT_API_KEY_NAME",
]
