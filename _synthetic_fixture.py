"""Synthetic Pune-corridor graph fixture for Orbis-Edge Lite P0.

Explicitly marked: synthetic. No real TomTom data. For research/demo only.
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional

__markers__ = ["__synthetic__"]  # explicit marker for synthetic fixtures

DEFAULT_BATTERY_CAPACITY_KWH = 40.0
DEFAULT_MIN_RESERVE_PCT = 20.0


class ConnectorType(Enum):
    J1772 = auto()
    CCS = auto()
    CHADEMO = auto()
    TESLA = auto()


class RestrictionState(Enum):
    NONE = auto()
    TOLL_ONLY = auto()
    WEIGHT_LIMIT = auto()
    HEIGHT_LIMIT = auto()
    CLOSED = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class Node:
    """Intersection or waypoint in the corridor graph."""

    id: str
    lat: float  # synthetic latitude
    lon: float  # synthetic longitude

    def __post_init__(self) -> None:
        object.__setattr__(self, "_synthetic_marker", True)


@dataclass(frozen=True)
class Edge:
    """Directed road segment between two nodes."""

    source: Node
    target: Node
    distance_km: float
    cost_time_s: Optional[float] = None  # default = distance_km * 60s/km
    toll: bool = False
    restriction: RestrictionState = RestrictionState.NONE
    connector: Optional[ConnectorType] = None
    source_timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if self.cost_time_s is None:
            object.__setattr__(self, "cost_time_s", self.distance_km * 60.0)
        object.__setattr__(self, "_synthetic_marker", True)


@dataclass(frozen=True)
class Charger:
    """Charging station in the corridor."""

    node_id: str
    connector: ConnectorType
    max_kw: float
    price_per_kwh: Optional[float] = None
    source_timestamp: float = field(default_factory=time.time)


@dataclass(slots=True, frozen=False)
class SyntheticPuneGraph:
    """Synthetic Pune Hinjewadi-to-Kothrud corridor graph.

    Nodes and edges are synthetic approximations for research purposes only.
    No real TomTom data is included.
    """

    # Explicit synthetic marker
    _synthetic_marker: bool = True

    # Graph topology (mutable for fixture setup)
    nodes: Dict[str, Node] = field(default_factory=dict)
    edges: Dict[str, Edge] = field(default_factory=dict)
    chargers: Dict[str, Charger] = field(default_factory=dict)

    # Vehicle state (simulated)
    battery_soc_pct: float = 78.0
    battery_capacity_kwh: float = DEFAULT_BATTERY_CAPACITY_KWH
    min_reserve_pct: float = DEFAULT_MIN_RESERVE_PCT
    energy_consumption_kwh_per_km: float = 0.2
    connector_type: ConnectorType = ConnectorType.CCS

    # Metadata
    fixture_version: str = "P0-synthetic-v1"
    source: str = "synthetic_fixture"
    timestamp: float = field(default_factory=time.time)

    def data_age_s(self) -> float:
        """Return age of this fixture snapshot in seconds."""
        return round(max(0.0, time.time() - self.timestamp), 3)

    def add_node(self, node_id: str, lat: float, lon: float) -> None:
        """Add a synthetic node to the corridor."""
        self.nodes[node_id] = Node(id=node_id, lat=lat, lon=lon)

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        distance_km: float,
        *,
        toll: bool = False,
        restriction: RestrictionState = RestrictionState.NONE,
        connector: Optional[ConnectorType] = None,
    ) -> None:
        """Add a directed synthetic edge."""
        edge = Edge(
            source=self.nodes[source_id],
            target=self.nodes[target_id],
            distance_km=distance_km,
            toll=toll,
            restriction=restriction,
            connector=connector,
        )
        key = f"{source_id}->{target_id}"
        self.edges[key] = edge

    def add_charger(self, node_id: str, connector: ConnectorType, max_kw: float) -> None:
        """Add a charging station at a node."""
        self.chargers[node_id] = Charger(node_id=node_id, connector=connector, max_kw=max_kw)

    def shortest_path(
        self,
        start_id: str,
        target_id: str,
        *,
        avoid_toll: bool = False,
        allow_toll: bool = True,
    ) -> Optional[List[str]]:
        """Dijkstra path finder on the directed synthetic graph.

        Skips CLOSED and UNKNOWN restricted edges (fail-closed).
        Returns list of node IDs from start to target, or None if unreachable.
        """
        if start_id not in self.nodes or target_id not in self.nodes:
            return None

        adj: Dict[str, List[tuple[float, str]]] = {n: [] for n in self.nodes}
        for edge in self.edges.values():
            if edge.restriction in (RestrictionState.CLOSED, RestrictionState.UNKNOWN):
                continue
            if not allow_toll and edge.toll:
                continue
            cost = edge.cost_time_s if edge.cost_time_s is not None else edge.distance_km * 60.0
            if avoid_toll and edge.toll:
                cost += 1000.0
            adj[edge.source.id].append((cost, edge.target.id))

        dist: Dict[str, float] = {n: float("inf") for n in self.nodes}
        prev: Dict[str, Optional[str]] = {n: None for n in self.nodes}
        dist[start_id] = 0.0
        pq: List[tuple[float, str]] = [(0.0, start_id)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            if u == target_id:
                break
            for w, v in adj[u]:
                if dist[v] > d + w:
                    dist[v] = d + w
                    prev[v] = u
                    heapq.heappush(pq, (dist[v], v))

        if dist[target_id] == float("inf"):
            return None

        path: List[str] = []
        at: Optional[str] = target_id
        while at is not None:
            path.append(at)
            at = prev[at]
        path.reverse()
        return path if path[0] == start_id else None

    def path_distance_km(self, path: List[str]) -> Optional[float]:
        """Compute total distance along path, or None if any edge is missing."""
        if not path or len(path) < 2:
            return None
        total = 0.0
        for i in range(len(path) - 1):
            edge = self.edges.get(f"{path[i]}->{path[i + 1]}")
            if edge is None:
                return None
            total += edge.distance_km
        return round(total, 3)

    def range_km(
        self,
        soc_pct: Optional[float] = None,
        energy_consumption_kwh_per_km: Optional[float] = None,
    ) -> float:
        """Estimate maximum driveable range in km given SOC."""
        soc = soc_pct if soc_pct is not None else self.battery_soc_pct
        cons = (
            energy_consumption_kwh_per_km
            if energy_consumption_kwh_per_km is not None
            else self.energy_consumption_kwh_per_km
        )
        if cons is None or cons <= 0:
            raise ValueError("energy_consumption_kwh_per_km must be positive")
        usable_kwh = (max(0.0, soc) / 100.0) * self.battery_capacity_kwh
        return usable_kwh / cons

    def check_path_feasibility(
        self,
        path: Optional[List[str]],
        soc_pct: Optional[float] = None,
        energy_consumption_kwh_per_km: Optional[float] = None,
        connector_type: Optional[ConnectorType] = None,
    ) -> tuple[bool, Optional[str]]:
        """Validate path topology, restrictions, connector, and 20% minimum reserve.

        Returns (is_feasible, failure_reason). Fails closed on missing/unknown data.
        """
        if not path or len(path) < 2:
            return False, "no_path_available"

        soc = soc_pct if soc_pct is not None else self.battery_soc_pct
        cons = (
            energy_consumption_kwh_per_km
            if energy_consumption_kwh_per_km is not None
            else self.energy_consumption_kwh_per_km
        )
        conn = connector_type if connector_type is not None else self.connector_type

        if cons is None or cons <= 0:
            return False, "unknown_energy_consumption"
        if soc is None or soc < 0 or soc > 100:
            return False, "invalid_battery_soc"

        total_dist = 0.0
        for i in range(len(path) - 1):
            edge = self.edges.get(f"{path[i]}->{path[i + 1]}")
            if edge is None:
                return False, "missing_edge"
            if edge.restriction == RestrictionState.CLOSED:
                return False, "road_closed"
            if edge.restriction == RestrictionState.UNKNOWN:
                return False, "unknown_restriction"
            if edge.connector is not None and edge.connector != conn:
                return False, "incompatible_connector"
            total_dist += edge.distance_km

        needed_kwh = total_dist * cons
        remaining_kwh = (soc / 100.0) * self.battery_capacity_kwh - needed_kwh
        remaining_pct = (remaining_kwh / self.battery_capacity_kwh) * 100.0
        if remaining_pct < self.min_reserve_pct:
            return False, "insufficient_battery_reserve"
        return True, None

    def path_is_feasible(self, path: Optional[List[str]], soc_pct: Optional[float] = None) -> bool:
        """Check if a path is feasible given battery SOC and constraints."""
        ok, _ = self.check_path_feasibility(path, soc_pct=soc_pct)
        return ok


def make_synthetic_pune_fixture() -> SyntheticPuneGraph:
    """Build a minimal synthetic Pune corridor graph for P0 research.

    Nodes approximate Hinjewadi (IT park area) to Kothrud (residential area)
    along the main corridor roads. All data is synthetic and explicitly marked.
    """
    g = SyntheticPuneGraph()

    g.add_node("HI", 18.5742, 73.9168)  # Hinjewadi start
    g.add_node("IC1", 18.5600, 73.9400)  # Intermediate 1
    g.add_node("BP1", 18.5540, 73.9590)  # Toll-free bypass junction (synthetic)
    g.add_node("IC2", 18.5450, 73.9550)  # Intermediate 2
    g.add_node("KA", 18.5200, 73.9800)  # Kothrud end

    g.add_edge("HI", "IC1", 4.5, toll=False, connector=ConnectorType.CCS)
    g.add_edge("IC1", "IC2", 3.2, toll=True, restriction=RestrictionState.TOLL_ONLY, connector=ConnectorType.CCS)
    # Longer toll-free alternate around IC1->IC2 so allow_toll=False demonstrates real rerouting
    g.add_edge("IC1", "BP1", 3.0, toll=False, restriction=RestrictionState.NONE, connector=ConnectorType.CCS)
    g.add_edge("BP1", "IC2", 2.8, toll=False, restriction=RestrictionState.NONE, connector=ConnectorType.CCS)
    g.add_edge("IC2", "KA", 5.1, toll=False, connector=ConnectorType.CCS)

    g.add_charger("HI", ConnectorType.CCS, 50.0)
    g.add_charger("KA", ConnectorType.CCS, 30.0)

    g.battery_soc_pct = 78.0
    g.battery_capacity_kwh = DEFAULT_BATTERY_CAPACITY_KWH
    g.min_reserve_pct = DEFAULT_MIN_RESERVE_PCT
    g.energy_consumption_kwh_per_km = 0.2
    g.connector_type = ConnectorType.CCS

    return g


synthetic_pune_fixture = make_synthetic_pune_fixture()

__all__ = [
    "Node",
    "Edge",
    "ConnectorType",
    "RestrictionState",
    "Charger",
    "SyntheticPuneGraph",
    "DEFAULT_BATTERY_CAPACITY_KWH",
    "DEFAULT_MIN_RESERVE_PCT",
    "make_synthetic_pune_fixture",
    "synthetic_pune_fixture",
]
