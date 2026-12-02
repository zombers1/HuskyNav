"""Load and search the verified local campus dataset."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.models.api import Building
from app.routing.graph import load_graph
from app.routing.search import PedestrianGraph

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


@dataclass
class CampusData:
    buildings: list[Building]
    by_id: dict[str, Building]
    graph: PedestrianGraph
    walking_speed_mps: float


@lru_cache(maxsize=1)
def get_campus_data() -> CampusData:
    raw_buildings = json.loads(
        (DATA_DIR / "buildings.json").read_text(encoding="utf-8")
    )
    buildings = [Building.model_validate(item) for item in raw_buildings]
    speed = float(os.getenv("HUSKYNAV_WALKING_SPEED_MPS", "1.4"))
    if speed <= 0:
        raise ValueError("HUSKYNAV_WALKING_SPEED_MPS must be positive")
    return CampusData(
        buildings=buildings,
        by_id={building.id: building for building in buildings},
        graph=PedestrianGraph(load_graph(DATA_DIR / "pedestrian_graph.json")),
        walking_speed_mps=speed,
    )


def search_buildings(buildings: list[Building], query: str) -> list[Building]:
    needle = query.strip().casefold()
    if not needle:
        return buildings
    return [
        building
        for building in buildings
        if any(
            needle in value.casefold()
            for value in [building.name, building.abbreviation or "", *building.aliases]
        )
    ]
