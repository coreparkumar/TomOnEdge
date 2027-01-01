"""Focused tests for the synthetic Pune corridor fixture (P0)."""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from _synthetic_fixture import (
    make_synthetic_pune_fixture,
    SyntheticPuneGraph,
    ConnectorType,
    RestrictionState,
)


def test_fixture_is_synthetic():
    """Explicit marker that this is a synthetic fixture, not real data."""
    g = make_synthetic_pune_fixture()
    assert g._synthetic_marker is True
    assert g.source == "synthetic_fixture"


def test_graph_has_required_nodes():
    """P0: fixture must have HI, IC1, IC2, KA nodes for the corridor."""
    g = make_synthetic_pune_fixture()
    required = {"HI", "IC1", "IC2", "KA"}
    assert required.issubset(g.nodes.keys()), f"Missing nodes: {required - g.nodes.keys()}"


def test_graph_has_directed_edges():
    """P0: fixture must have edges forming a path from start to end."""
    g = make_synthetic_pune_fixture()
    required_keys = {"HI->IC1", "IC1->IC2", "IC2->KA"}
    assert required_keys.issubset(g.edges.keys()), f"Missing edges: {required_keys - g.edges.keys()}"


def test_edges_have_required_attributes():
    """Each edge must have distance, toll, restriction, connector."""
    g = make_synthetic_pune_fixture()
    for key, edge in g.edges.items():
        assert hasattr(edge, "distance_km"), f"Edge {key} missing distance_km"
        assert hasattr(edge, "toll"), f"Edge {key} missing toll"
        assert hasattr(edge, "restriction"), f"Edge {key} missing restriction"
        assert hasattr(edge, "connector"), f"Edge {key} missing connector"


def test_chargers_present():
    """P0: chargers at start and end nodes."""
    g = make_synthetic_pune_fixture()
    assert "HI" in g.chargers, "Missing charger at HI (start)"
    assert "KA" in g.chargers, "Missing charger at KA (end)"


def test_battery_range_calculation():
    """P0: range must be computable from SOC and consumption."""
    g = make_synthetic_pune_fixture()
    range_km = g.range_km()
    assert isinstance(range_km, float)
    assert range_km > 0


def test_shortest_path_exists():
    """P0: there must be a path from HI to KA."""
    g = make_synthetic_pune_fixture()
    path = g.shortest_path("HI", "KA")
    assert path is not None, "No path from HI to KA in synthetic fixture"
    assert path[0] == "HI", "Path must start at HI"
    assert path[-1] == "KA", "Path must end at KA"


def test_path_feasibility_with_sufficient_battery():
    """P0: feasible path with full battery."""
    g = make_synthetic_pune_fixture()
    path = g.shortest_path("HI", "KA")
    assert g.path_is_feasible(path, soc_pct=80) is True


def test_path_infeasible_with_insufficient_battery():
    """P0: infeasible path with very low battery."""
    g = make_synthetic_pune_fixture()
    path = g.shortest_path("HI", "KA")
    assert g.path_is_feasible(path, soc_pct=5) is False


def test_toll_edge_penalty():
    """P0: toll edges should be detectable."""
    g = make_synthetic_pune_fixture()
    # IC1->IC2 is toll=True
    assert g.edges["IC1->IC2"].toll is True
    assert g.edges["HI->IC1"].toll is False


def test_restriction_states():
    """P0: restriction states must be set correctly."""
    g = make_synthetic_pune_fixture()
    assert g.edges["IC1->IC2"].restriction == RestrictionState.TOLL_ONLY


def test_connector_types():
    """P0: connector types must be set on edges."""
    g = make_synthetic_pune_fixture()
    assert g.edges["HI->IC1"].connector == ConnectorType.CCS
    assert g.edges["IC1->IC2"].connector == ConnectorType.CCS


def test_fixture_version():
    """P0: fixture must have version tracking."""
    g = make_synthetic_pune_fixture()
    assert g.fixture_version == "P0-synthetic-v1"


def test_energy_consumption():
    """P0: energy consumption config must be present."""
    g = make_synthetic_pune_fixture()
    assert g.energy_consumption_kwh_per_km == 0.2


def test_add_node_and_edge():
    """P0: should be able to add nodes and edges dynamically."""
    g = SyntheticPuneGraph()
    g.add_node("A", 1.0, 2.0)
    g.add_node("B", 3.0, 4.0)
    g.add_edge("A", "B", 5.0, connector=ConnectorType.CCS)
    assert "A" in g.nodes
    assert "B" in g.nodes
    key = "A->B"
    assert key in g.edges
    assert g.edges[key].distance_km == 5.0


def test_path_feasibility_with_connector_mismatch():
    """P0: path should be infeasible with incompatible connector."""
    g = make_synthetic_pune_fixture()
    # Set a different connector type on the graph
    g.connector_type = ConnectorType.CHADEMO
    path = g.shortest_path("HI", "KA")
    assert g.path_is_feasible(path) is False


def test_range_with_low_soc():
    """P0: range decreases with lower SOC."""
    g = make_synthetic_pune_fixture()
    full_range = g.range_km(soc_pct=100)
    low_range = g.range_km(soc_pct=20)
    assert low_range < full_range


def test_toll_free_reroute_uses_bypass():
    """P0: allow_toll=False deterministically reroutes through BP1 (15.4 km, no tolls)."""
    g = make_synthetic_pune_fixture()
    tolled = g.shortest_path("HI", "KA", allow_toll=True)
    toll_free = g.shortest_path("HI", "KA", allow_toll=False)
    assert tolled == ["HI", "IC1", "IC2", "KA"]
    assert toll_free == ["HI", "IC1", "BP1", "IC2", "KA"]
    assert g.path_distance_km(tolled) == 12.8
    assert g.path_distance_km(toll_free) == 15.4
    for i in range(len(toll_free) - 1):
        assert g.edges[f"{toll_free[i]}->{toll_free[i+1]}"].toll is False


def test_toll_free_bypass_rejected_when_reserve_too_low():
    """P0: at 27% SOC, shorter tolled path passes (>=20%) while longer bypass fails (<20%)."""
    g = make_synthetic_pune_fixture()
    tolled = g.shortest_path("HI", "KA", allow_toll=True)
    toll_free = g.shortest_path("HI", "KA", allow_toll=False)
    assert g.check_path_feasibility(tolled, soc_pct=27.0) == (True, None)
    assert g.check_path_feasibility(toll_free, soc_pct=27.0) == (False, "insufficient_battery_reserve")


def test_unknown_restriction_fails_closed():
    """P0: UNKNOWN edge restriction is never traversed by Dijkstra."""
    g = SyntheticPuneGraph()
    g.add_node("A", 18.5, 73.9)
    g.add_node("B", 18.6, 74.0)
    g.add_edge("A", "B", 2.0, restriction=RestrictionState.UNKNOWN, connector=ConnectorType.CCS)
    assert g.shortest_path("A", "B") is None


if __name__ == "__main__":
    # Run all tests and report
    import pytest

    exit_code = pytest.main([__file__, "-v"])
    sys.exit(exit_code)
