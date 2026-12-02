from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class BuildingSource(BaseModel):
    names: str
    name_url: str
    geometry: str
    access_node: str
    access: str
    osm_timestamp: str


class Entrance(BaseModel):
    latitude: float
    longitude: float
    osm_node_id: str


class Building(BaseModel):
    id: str
    name: str
    abbreviation: Optional[str]  # noqa: UP007 - supports Python 3.9 at runtime
    aliases: list[str]
    category: Literal[
        "academic", "residence", "dining", "library", "recreation", "other"
    ]
    latitude: float
    longitude: float
    access_node_id: str
    access_latitude: float
    access_longitude: float
    entrance: Optional[Entrance]  # noqa: UP007 - supports Python 3.9 at runtime
    source: BuildingSource


class RouteRequest(BaseModel):
    start_id: str = Field(min_length=1)
    destination_id: str = Field(min_length=1)
    algorithm: Literal["dijkstra", "astar"] = "astar"


class LineStringGeometry(BaseModel):
    type: Literal["LineString"] = "LineString"
    coordinates: list[tuple[float, float]]


class RouteResponse(BaseModel):
    start: Building
    destination: Building
    geometry: LineStringGeometry
    distance_m: float
    duration_s: float
    algorithm: Literal["dijkstra", "astar"]
