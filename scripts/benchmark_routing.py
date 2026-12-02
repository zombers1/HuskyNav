"""Compare routing algorithms on the imported Storrs pedestrian graph."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.routing.graph import load_graph  # noqa: E402
from app.routing.search import PedestrianGraph  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=30)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")

    graph_data = load_graph(ROOT / "data" / "pedestrian_graph.json")
    graph = PedestrianGraph(graph_data)
    buildings = {
        item["id"]: item
        for item in json.loads((ROOT / "data" / "buildings.json").read_text())
    }
    pairs = [
        ("hbl", "su"),
        ("northwest-dining", "src"),
        ("mrh", "chm"),
        ("wcb", "busn"),
        ("aust", "rowe"),
    ]
    print(f"OSM timestamp: {graph_data['metadata']['osm_timestamp']}")
    print(f"Graph: {len(graph.nodes)} nodes, {len(graph_data['edges'])} directed edges")
    print(f"Repeats per algorithm per pair: {args.repeats}")
    print("pair,algorithm,distance_m,explored_nodes,median_ms")
    for start_id, destination_id in pairs:
        start = buildings[start_id]["access_node_id"]
        destination = buildings[destination_id]["access_node_id"]
        distances = []
        for algorithm in ("dijkstra", "astar"):
            measurements = []
            result = None
            for _ in range(args.repeats):
                begin = perf_counter()
                result = graph.shortest_path(start, destination, algorithm)
                measurements.append((perf_counter() - begin) * 1000)
            assert result is not None
            distances.append(result.distance_m)
            print(
                f"{start_id}->{destination_id},{algorithm},{result.distance_m:.1f},{result.explored_nodes},{statistics.median(measurements):.3f}"
            )
        if abs(distances[0] - distances[1]) > 1e-6:
            raise AssertionError(
                f"Algorithms disagree for {start_id}->{destination_id}"
            )


if __name__ == "__main__":
    main()
