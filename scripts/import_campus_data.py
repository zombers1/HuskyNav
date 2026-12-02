"""Cache one bounded OSM extract and build the local pedestrian graph/directory."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.routing.graph import build_graph, haversine_m  # noqa: E402

DATA = ROOT / "data"
CACHE = DATA / "cache" / "storrs-overpass.json"
GRAPH = DATA / "pedestrian_graph.json"
CURATED = DATA / "buildings_source.json"
DIRECTORY = DATA / "buildings.json"
DEFAULT_OVERPASS = "https://overpass-api.de/api/interpreter"
QUERY = """[out:json][timeout:120];
(way["highway"](41.799,-72.268,41.814,-72.244);
 way["building"](41.799,-72.268,41.814,-72.244);
 node["entrance"](41.799,-72.268,41.814,-72.244););
(._;>;);out body;"""


def fetch_extract() -> dict[str, Any]:
    """Make one bounded request and cache the exact response for reproducibility."""
    request = Request(
        os.getenv("HUSKYNAV_OVERPASS_URL", DEFAULT_OVERPASS),
        data=urlencode({"data": QUERY}).encode(),
        headers={
            "User-Agent": "HuskyNav/0.1 (unofficial student project; one-time campus extract)"
        },
    )
    with urlopen(request, timeout=180) as response:
        extract = json.load(response)
    if not extract.get("elements") or not extract.get("osm3s", {}).get(
        "timestamp_osm_base"
    ):
        raise ValueError("Overpass returned an empty or unversioned extract")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    temporary = CACHE.with_suffix(".tmp")
    temporary.write_text(json.dumps(extract), encoding="utf-8")
    temporary.replace(CACHE)
    return extract


def polygon_centroid(
    way: dict[str, Any], osm_nodes: dict[int, dict[str, Any]]
) -> tuple[float, float]:
    """Area centroid of an OSM building footprint in local lon/lat coordinates."""
    points = [
        (osm_nodes[node]["lon"], osm_nodes[node]["lat"])
        for node in way["nodes"]
        if node in osm_nodes
    ]
    if len(points) < 3:
        raise ValueError(f"Building way {way['id']} lacks a polygon")
    if points[0] != points[-1]:
        points.append(points[0])
    origin_lon, origin_lat = points[0]
    points = [(lon - origin_lon, lat - origin_lat) for lon, lat in points]
    twice_area = 0.0
    weighted_lon = weighted_lat = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(points, points[1:]):
        cross = lon1 * lat2 - lon2 * lat1
        twice_area += cross
        weighted_lon += (lon1 + lon2) * cross
        weighted_lat += (lat1 + lat2) * cross
    if abs(twice_area) < 1e-12:
        raise ValueError(f"Building way {way['id']} has no area")
    return origin_lat + weighted_lat / (3 * twice_area), origin_lon + weighted_lon / (
        3 * twice_area
    )


def build_directory(
    extract: dict[str, Any], graph: dict[str, Any]
) -> list[dict[str, Any]]:
    curated = json.loads(CURATED.read_text(encoding="utf-8"))
    osm_nodes = {
        item["id"]: item for item in extract["elements"] if item["type"] == "node"
    }
    osm_ways = {
        item["id"]: item for item in extract["elements"] if item["type"] == "way"
    }
    results = []
    ids = set()
    for item in curated:
        if item["id"] in ids:
            raise ValueError(f"Duplicate building ID: {item['id']}")
        ids.add(item["id"])
        way = osm_ways[item["osm_way_id"]]
        if "building" not in way.get("tags", {}):
            raise ValueError(f"Way {way['id']} is not a building")
        access_id = str(item["access_node_id"])
        if access_id not in graph["nodes"]:
            raise ValueError(
                f"Access node {access_id} for {item['id']} is not in the walking graph"
            )
        latitude, longitude = polygon_centroid(way, osm_nodes)
        access_lat, access_lon = graph["nodes"][access_id]
        if haversine_m(latitude, longitude, access_lat, access_lon) > 80:
            raise ValueError(
                f"Access node for {item['id']} is more than 80 m from its mapped building"
            )
        entrance_id = item.get("entrance_node_id")
        entrance = None
        if entrance_id is not None:
            if entrance_id not in way["nodes"] or not osm_nodes[entrance_id].get(
                "tags", {}
            ).get("entrance"):
                raise ValueError(
                    f"Entrance {entrance_id} for {item['id']} is not tagged on the OSM building"
                )
            if str(entrance_id) != access_id:
                raise ValueError(
                    f"Entrances need a directly connected footway for {item['id']}"
                )
            entrance = {
                "latitude": osm_nodes[entrance_id]["lat"],
                "longitude": osm_nodes[entrance_id]["lon"],
                "osm_node_id": str(entrance_id),
            }
        results.append(
            {
                "id": item["id"],
                "name": item["name"],
                "abbreviation": item.get("abbreviation"),
                "aliases": item.get("aliases", []),
                "category": item["category"],
                "latitude": round(latitude, 7),
                "longitude": round(longitude, 7),
                "access_node_id": access_id,
                "access_latitude": access_lat,
                "access_longitude": access_lon,
                "entrance": entrance,
                "source": {
                    "names": "UConn Storrs campus map (2024-09-04)",
                    "name_url": "https://uconn.edu/wp-content/uploads/2024/09/11X17-PrintedMap-090424_FY2024.pdf",
                    "geometry": f"OpenStreetMap way/{way['id']}",
                    "access_node": f"OpenStreetMap node/{access_id}",
                    "access": item["access_note"],
                    "osm_timestamp": graph["metadata"]["osm_timestamp"],
                },
            }
        )
    if results:
        adjacency: dict[str, list[str]] = {}
        for edge in graph["edges"]:
            adjacency.setdefault(edge["source"], []).append(edge["target"])
        reached = {results[0]["access_node_id"]}
        pending = list(reached)
        while pending:
            for neighbor in adjacency.get(pending.pop(), []):
                if neighbor not in reached:
                    reached.add(neighbor)
                    pending.append(neighbor)
        disconnected = [
            item["id"] for item in results if item["access_node_id"] not in reached
        ]
        if disconnected:
            raise ValueError(f"Directory access nodes are disconnected: {disconnected}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh", action="store_true", help="Download a fresh bounded OSM extract"
    )
    args = parser.parse_args()
    if args.refresh or not CACHE.exists():
        extract = fetch_extract()
    else:
        extract = json.loads(CACHE.read_text(encoding="utf-8"))
    graph = build_graph(extract)
    if not graph["edges"]:
        raise ValueError("No walkable edges were found")
    directory = build_directory(extract, graph)
    GRAPH.write_text(json.dumps(graph, separators=(",", ":")), encoding="utf-8")
    DIRECTORY.write_text(json.dumps(directory, indent=2), encoding="utf-8")
    print(f"OSM timestamp: {graph['metadata']['osm_timestamp']}")
    print(f"Graph: {len(graph['nodes'])} nodes, {len(graph['edges'])} directed edges")
    print(f"Verified directory entries: {len(directory)}")


if __name__ == "__main__":
    main()
