"""Convert OSM ways into a pedestrian graph without geometry-based joins."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

EARTH_RADIUS_M = 6_371_000.0
PEDESTRIAN_HIGHWAYS = {
    "footway",
    "path",
    "pedestrian",
    "steps",
    "living_street",
    "track",
}
FOOT_PERMITTED = {"yes", "designated", "permissive", "official"}
FOOT_FORBIDDEN = {
    "no",
    "private",
    "customers",
    "delivery",
    "permit",
    "agricultural",
    "forestry",
    "destination",
    "discouraged",
    "use_sidepath",
}
IMPASSABLE_BARRIERS = {
    "fence",
    "wall",
    "hedge",
    "stile",
    "turnstile",
    "gate",
    "lift_gate",
    "swing_gate",
}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 coordinates in meters."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def is_walkable(tags: dict[str, str]) -> bool:
    """Conservatively select mapped pedestrian ways; do not assume roads are paths."""
    highway = tags.get("highway")
    foot = tags.get("foot")
    if foot in FOOT_FORBIDDEN:
        return False
    if tags.get("access") in FOOT_FORBIDDEN and foot not in FOOT_PERMITTED:
        return False
    if highway in PEDESTRIAN_HIGHWAYS:
        return True
    return highway in {"service", "cycleway"} and foot in FOOT_PERMITTED


def is_passable_node(tags: dict[str, str]) -> bool:
    if tags.get("foot") in FOOT_FORBIDDEN:
        return False
    if tags.get("access") in FOOT_FORBIDDEN and tags.get("foot") not in FOOT_PERMITTED:
        return False
    return tags.get("barrier") not in IMPASSABLE_BARRIERS


def build_graph(extract: dict[str, Any]) -> dict[str, Any]:
    """Connect consecutive OSM node IDs only, preserving way tags per directed edge."""
    osm_nodes = {
        element["id"]: element
        for element in extract["elements"]
        if element["type"] == "node"
    }
    nodes: dict[str, list[float]] = {}
    edges: list[dict[str, Any]] = []
    for way in extract["elements"]:
        if way["type"] != "way" or not is_walkable(way.get("tags", {})):
            continue
        tags = way.get("tags", {})
        way_nodes = way.get("nodes", [])
        for source_id, target_id in zip(way_nodes, way_nodes[1:]):
            source = osm_nodes.get(source_id)
            target = osm_nodes.get(target_id)
            if not source or not target:
                continue
            if not is_passable_node(source.get("tags", {})) or not is_passable_node(
                target.get("tags", {})
            ):
                continue
            source_key, target_key = str(source_id), str(target_id)
            nodes[source_key] = [source["lat"], source["lon"]]
            nodes[target_key] = [target["lat"], target["lon"]]
            distance = haversine_m(
                source["lat"], source["lon"], target["lat"], target["lon"]
            )
            edge = {
                "source": source_key,
                "target": target_key,
                "distance_m": distance,
                "way_id": way["id"],
                "tags": tags,
            }
            oneway_foot = tags.get("oneway:foot")
            if oneway_foot != "-1":
                edges.append(edge)
            if oneway_foot not in {"yes", "1", "true"}:
                edges.append({**edge, "source": target_key, "target": source_key})
    return {
        "metadata": {
            "source": "OpenStreetMap contributors via Overpass API",
            "osm_timestamp": extract.get("osm3s", {}).get("timestamp_osm_base"),
            "bbox": [41.799, -72.268, 41.814, -72.244],
            "edge_distance": "Haversine meters, unrounded",
        },
        "nodes": nodes,
        "edges": edges,
    }


def load_graph(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as source:
        return json.load(source)
