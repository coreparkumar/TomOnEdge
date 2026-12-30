"""Synthetic Pune-corridor graph fixture for Orbis-Edge Lite P0.

Explicitly marked: synthetic. No real TomTom data. For research/demo only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional

__markers__ = ["__synthetic__"]  # explicit marker for synthetic fixtures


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


@dataclass(frozen=True)
class Node:
    """Intersection or waypoint in the corridor graph."""

    id: str
    lat: float  # synthetic latitude
    lon: float  # synthetic longitude

    def __post__(self) -> None:
        # explicit synthetic marker
        if not hasattr(self, "_synthetic_marker"):
            object.__setattr__(self, "_synthetic_marker", True)


@dataclass(frozen=True)
class Edge:
    """Directed road segment between two nodes."""

    source: Node
    target: Node
    distance_km: float
    cost_time_s: float = field(default=None)  # default = distance_km * 60s/km
    toll: bool = False
    restriction: RestrictionState = RestrictionState.NONE
    connector: Optional[ConnectorType] = None
    source_timestamp: float = field(default=None)  # synthetic fixture timestamp

    def __post__(self) -> None:
        if not hasattr(self, "_synthetic_marker"):
            object.__setattr__(self, "_synthetic_marker", True)


@dataclass(frozen=True)
class Charger:
    """ charging station in the corridor."""

    node_id: str
    connector: ConnectorType
    max_kw: float
    price_per_kwh: Optional[float] = None
    source_timestamp: float = field(default=None)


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

    # Vehicle state (simulated) - not frozen so we can set defaults
    battery_soc_pct: float = 78.0  # state of charge
    energy_consumption_kwh_per_km: float = 0.2  # kWh per km
    connector_type: ConnectorType = ConnectorType.CCS

    # Metadata
    fixture_version: str = "P0-synthetic-v1"
    source: str = "synthetic_fixture"
    timestamp: float = field(default_factory=lambda: __import__("time").time())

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
        self, start_id: str, target_id: str, *, avoid_toll: bool = False
    ) -> Optional[List[str]]:
        """Simple Dijkstra path finder on the synthetic graph.

        Returns list of node IDs from start to target, or None if no path.
        """
        import heapq

        if start_id not in self.nodes or target_id not in self.nodes:
            return None

        # Build adjacency with cost
        adj: Dict[str, List[tuple[float, str]]] = {n: [] for n in self.nodes}
        for key, edge in self.edges.items():
            cost = edge.distance_km * 60.0  # approximate time cost
            if avoid_toll and edge.toll:
                cost += 1000.0  # penalize toll edges
            adj[edge.source.id].append((cost, edge.target.id))

        dist: Dict[str, float] = {n: float("inf") for n in self.nodes}
        prev: Dict[str, Optional[str]] = {n: None for n in self.nodes}
        dist[start_id] = 0.0
        pq = [(0.0, start_id)]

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

        # Reconstruct path
        path: List[str] = []
        at = target_id
        while at is not None:
            path.append(at)
            at = prev[at]
        path.reverse()
        return path if path[0] == start_id else None

    def range_km(self, soc_pct: Optional[float] = None) -> float:
        """Estimate maximum driveable range in km given SOC."""
        soc = soc_pct if soc_pct is not None else self.battery_soc_pct
        usable_kwh = soc / 100.0 * 40.0  # assume 40 kWh usable buffer
        return usable_kwh / self.energy_consumption_kwh_per_km

    def path_is_feasible(self, path: List[str], soc_pct: Optional[float] = None) -> bool:
        """Check if a path is feasible given battery SOC and constraints."""
        if not path or len(path) < 2:
            return False

        soc = soc_pct if soc_pct is not None else self.battery_soc_pct
        total_dist = 0.0

        for i in range(len(path) - 1):
            key = f"{path[i]}->{path[i+1]}"
            edge = self.edges.get(key)
            if edge is None:
                return False  # missing edge
            total_dist += edge.distance_km

            # Check connector compatibility
            if edge.connector is not None and edge.connector != self.connector_type:
                return False  # incompatible connector

            # Check restrictions
            if edge.restriction == RestrictionState.CLOSED:
                return False  # can't traverse closed roads

        # Check battery reserve (must keep 20% minimum)
        usable_kwh = (soc / 100.0) * 40.0
        reserve_kwh = usable_kwh * 0.20
        driveable_kwh = usable_kwh - reserve_kwh
        needed_kwh = total_dist * self.energy_consumption_kwh_per_km

        return needed_kwh <= driveable_kwh


# ---------------------------------------------------------------------------
# Pre-built synthetic Pune-Hinjewadi-to-Kothrud corridor fixture
# ---------------------------------------------------------------------------

def make_synthetic_pune_fixture() -> SyntheticPuneGraph:
    """Build a minimal synthetic Pune corridor graph for P0 research.

    Nodes approximate Hinjewadi (IT park area) to Kothrud (residential area)
    along the main corridor roads. All data is synthetic and explicitly marked.
    """
    g = SyntheticPuneGraph()

    # Nodes (synthetic coordinates around Pune corridor)
    # HI: Hinjewadi start; KA: Kothrud end; via intermediate junctions
    g.add_node("HI", 18.5742, 73.9168)  # Hinjewadi start
    g.add_node("IC1", 18.5600, 73.9400)  # Intermediate 1
    g.add_node("IC2", 18.5450, 73.9550)  # Intermediate 2
    g.add_node("KA", 18.5200, 73.9800)  # Kothrud end

    # Edges (directed, synthetic distances in km)
    g.add_edge("HI", "IC1", 4.5, toll=False, connector=ConnectorType.CCS)
    g.add_edge("IC1", "IC2", 3.2, toll=True, restriction=RestrictionState.TOLL_ONLY, connector=ConnectorType.CCS)
    g.add_edge("IC2", "KA", 5.1, toll=False, connector=ConnectorType.CCS)

    # Chargers at select nodes
    g.add_charger("HI", ConnectorType.CCS, 50.0)
    g.add_charger("KA", ConnectorType.CCS, 30.0)

    # Vehicle defaults
    g.battery_soc_pct = 78.0
    g.energy_consumption_kwh_per_km = 0.2
    g.connector_type = ConnectorType.CCS

    return g


# ---------------------------------------------------------------------------
# Module-level fixture for direct import
# ---------------------------------------------------------------------------

synthetic_pune_fixture = make_synthetic_pune_fixture()

# Explicit synthetic marker on import
synthetic_pune_fixture._synthetic_marker = True  # type: ignore[attr-defined]

__all__ = [
    "Node",
    "Edge",
    "ConnectorType",
    "RestrictionState",
    "Charger",
    "SyntheticPuneGraph",
    "make_synthetic_pune_fixture",
    "synthetic_pune_fixture",
]
