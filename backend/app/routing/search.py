"""Shortest paths over the locally imported pedestrian graph."""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Any, Literal

from .graph import haversine_m

Algorithm = Literal["dijkstra", "astar"]


class UnknownNodeError(ValueError):
    pass


class NoRouteError(ValueError):
    pass


@dataclass(frozen=True)
class PathResult:
    node_ids: list[str]
    distance_m: float
    explored_nodes: int


class PedestrianGraph:
    def __init__(self, data: dict[str, Any]):
        self.nodes: dict[str, list[float]] = data["nodes"]
        self.adjacency: dict[str, list[tuple[str, float]]] = {
            node_id: [] for node_id in self.nodes
        }
        for edge in data["edges"]:
            self.adjacency[edge["source"]].append((edge["target"], edge["distance_m"]))

    def shortest_path(
        self, start: str, destination: str, algorithm: Algorithm = "astar"
    ) -> PathResult:
        if start not in self.nodes or destination not in self.nodes:
            raise UnknownNodeError(
                "Start or destination is not in the pedestrian graph"
            )
        if algorithm not in {"dijkstra", "astar"}:
            raise ValueError(f"Unsupported routing algorithm: {algorithm}")
        if start == destination:
            return PathResult([start], 0.0, 1)

        destination_lat, destination_lon = self.nodes[destination]

        def heuristic(node_id: str) -> float:
            if algorithm == "dijkstra":
                return 0.0
            lat, lon = self.nodes[node_id]
            return haversine_m(lat, lon, destination_lat, destination_lon)

        # Heap entries carry the best known distance to discard stale improvements.
        queue = [(heuristic(start), 0.0, start)]
        best_distance = {start: 0.0}
        previous: dict[str, str] = {}
        explored = 0
        while queue:
            _, distance, node_id = heapq.heappop(queue)
            if distance > best_distance[node_id]:
                continue
            explored += 1
            if node_id == destination:
                path = [destination]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                path.reverse()
                return PathResult(path, distance, explored)
            for neighbor, edge_distance in self.adjacency[node_id]:
                candidate = distance + edge_distance
                if candidate < best_distance.get(neighbor, math.inf):
                    best_distance[neighbor] = candidate
                    previous[neighbor] = node_id
                    heapq.heappush(
                        queue, (candidate + heuristic(neighbor), candidate, neighbor)
                    )
        raise NoRouteError("No connected pedestrian route exists between these points")
