import math

import pytest

from app.routing.graph import build_graph, haversine_m, is_walkable
from app.routing.search import NoRouteError, PedestrianGraph, UnknownNodeError


def small_graph() -> PedestrianGraph:
    nodes = {
        "a": [0.0, 0.0],
        "b": [0.0, 0.001],
        "c": [0.0, 0.002],
        "d": [0.001, 0.001],
        "e": [1.0, 1.0],
    }

    def edge(source: str, target: str) -> dict:
        a, b = nodes[source], nodes[target]
        return {"source": source, "target": target, "distance_m": haversine_m(*a, *b)}

    return PedestrianGraph(
        {
            "nodes": nodes,
            "edges": [
                edge("a", "b"),
                edge("b", "a"),
                edge("b", "c"),
                edge("c", "b"),
                edge("a", "d"),
                edge("d", "a"),
                edge("d", "c"),
                edge("c", "d"),
            ],
        }
    )


def test_haversine_distance_and_symmetry() -> None:
    distance = haversine_m(0, 0, 0, 0.001)
    assert 111 < distance < 112
    assert distance == pytest.approx(haversine_m(0, 0.001, 0, 0))
    assert haversine_m(41.8, -72.25, 41.8, -72.25) == 0


def test_graph_uses_osm_node_identity_and_respects_restrictions() -> None:
    extract = {
        "elements": [
            {"type": "node", "id": 1, "lat": 0, "lon": 0},
            {"type": "node", "id": 2, "lat": 0, "lon": 0.002},
            {"type": "node", "id": 3, "lat": -0.001, "lon": 0.001},
            {"type": "node", "id": 4, "lat": 0.001, "lon": 0.001},
            {
                "type": "node",
                "id": 5,
                "lat": 0,
                "lon": 0.003,
                "tags": {"barrier": "gate"},
            },
            {
                "type": "way",
                "id": 10,
                "nodes": [1, 2, 5],
                "tags": {"highway": "footway"},
            },
            {
                "type": "way",
                "id": 11,
                "nodes": [3, 4],
                "tags": {"highway": "footway", "bridge": "yes"},
            },
            {
                "type": "way",
                "id": 12,
                "nodes": [2, 4],
                "tags": {"highway": "service", "foot": "no"},
            },
            {
                "type": "way",
                "id": 13,
                "nodes": [1, 3],
                "tags": {"highway": "residential"},
            },
        ]
    }
    data = build_graph(extract)
    graph = PedestrianGraph(data)
    assert set(data["nodes"]) == {"1", "2", "3", "4"}
    assert data["edges"][0]["distance_m"] == pytest.approx(haversine_m(0, 0, 0, 0.002))
    with pytest.raises(NoRouteError):
        graph.shortest_path("1", "4")
    assert not is_walkable({"highway": "residential"})
    assert not is_walkable({"highway": "footway", "access": "private"})


def test_foot_specific_one_way_is_directed() -> None:
    extract = {
        "elements": [
            {"type": "node", "id": 1, "lat": 0, "lon": 0},
            {"type": "node", "id": 2, "lat": 0, "lon": 0.001},
            {
                "type": "way",
                "id": 20,
                "nodes": [1, 2],
                "tags": {"highway": "footway", "oneway:foot": "yes"},
            },
        ]
    }
    graph = PedestrianGraph(build_graph(extract))
    assert graph.shortest_path("1", "2").node_ids == ["1", "2"]
    with pytest.raises(NoRouteError):
        graph.shortest_path("2", "1")


@pytest.mark.parametrize("algorithm", ["dijkstra", "astar"])
def test_shortest_path_is_optimal(algorithm: str) -> None:
    result = small_graph().shortest_path("a", "c", algorithm)
    assert result.node_ids == ["a", "b", "c"]
    assert result.distance_m == pytest.approx(2 * haversine_m(0, 0, 0, 0.001))
    assert result.explored_nodes >= 3


def test_algorithms_agree_and_handle_edge_cases() -> None:
    graph = small_graph()
    assert math.isclose(
        graph.shortest_path("a", "c", "dijkstra").distance_m,
        graph.shortest_path("a", "c", "astar").distance_m,
    )
    assert graph.shortest_path("a", "a").node_ids == ["a"]
    assert graph.shortest_path("a", "a").distance_m == 0
    with pytest.raises(UnknownNodeError):
        graph.shortest_path("missing", "a")
    with pytest.raises(NoRouteError):
        graph.shortest_path("a", "e")
