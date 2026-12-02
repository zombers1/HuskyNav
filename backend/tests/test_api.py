from fastapi.testclient import TestClient

from app.main import app
from app.routing.search import PedestrianGraph
from app.services.campus import get_campus_data, search_buildings

client = TestClient(app)


def test_real_directory_has_connected_access_nodes() -> None:
    data = get_campus_data()
    assert len(data.buildings) == 10
    for building in data.buildings:
        assert building.access_node_id in data.graph.nodes
        assert (
            data.graph.shortest_path(
                data.buildings[0].access_node_id, building.access_node_id
            ).distance_m
            >= 0
        )


def test_building_search_matches_partial_name_and_abbreviation() -> None:
    buildings = get_campus_data().buildings
    assert [item.id for item in search_buildings(buildings, "  babBIDge ")] == ["hbl"]
    assert [item.id for item in search_buildings(buildings, "cHm")] == ["chm"]
    assert [item.id for item in search_buildings(buildings, "no match")] == []
    response = client.get("/api/buildings", params={"search": "dining"})
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ["northwest-dining"]


def test_building_detail_and_missing_building() -> None:
    assert client.get("/api/buildings/su").json()["name"] == "Student Union"
    assert client.get("/api/buildings/missing").status_code == 404


def test_route_returns_geojson_order_and_walking_time() -> None:
    response = client.post(
        "/api/routes",
        json={"start_id": "hbl", "destination_id": "su", "algorithm": "astar"},
    )
    assert response.status_code == 200
    route = response.json()
    assert route["geometry"]["type"] == "LineString"
    assert len(route["geometry"]["coordinates"]) > 2
    assert route["distance_m"] > 0
    assert route["duration_s"] > 0
    assert route["algorithm"] == "astar"
    first = route["geometry"]["coordinates"][0]
    assert first == [
        route["start"]["access_longitude"],
        route["start"]["access_latitude"],
    ]


def test_invalid_route_requests() -> None:
    assert (
        client.post(
            "/api/routes", json={"start_id": "none", "destination_id": "su"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/routes",
            json={"start_id": "hbl", "destination_id": "su", "algorithm": "invalid"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/routes", json={"start_id": "", "destination_id": "su"}
        ).status_code
        == 422
    )


def test_disconnected_route_returns_conflict(monkeypatch) -> None:
    data = get_campus_data()
    nodes = {
        building.access_node_id: [building.access_latitude, building.access_longitude]
        for building in data.buildings
    }
    monkeypatch.setattr(data, "graph", PedestrianGraph({"nodes": nodes, "edges": []}))
    response = client.post(
        "/api/routes", json={"start_id": "hbl", "destination_id": "su"}
    )
    assert response.status_code == 409
    assert "No connected pedestrian route" in response.json()["detail"]


def test_identical_endpoint_returns_valid_linestring() -> None:
    response = client.post(
        "/api/routes", json={"start_id": "hbl", "destination_id": "hbl"}
    )
    assert response.status_code == 200
    route = response.json()
    assert route["distance_m"] == 0
    assert len(route["geometry"]["coordinates"]) == 2
