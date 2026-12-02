"""FastAPI entry point for the HuskyNav API."""

import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.models.api import Building, LineStringGeometry, RouteRequest, RouteResponse
from app.routing.search import NoRouteError
from app.services.campus import get_campus_data, search_buildings


def allowed_origins() -> list[str]:
    """Read explicit development or deployment origins from the environment."""
    value = os.getenv(
        "HUSKYNAV_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    return [origin.strip() for origin in value.split(",") if origin.strip()]


class HealthResponse(BaseModel):
    status: str
    service: str


app = FastAPI(title="HuskyNav API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Report API availability independently of future map-data readiness."""
    return HealthResponse(status="ok", service="huskynav-api")


@app.get("/api/buildings", response_model=list[Building], tags=["buildings"])
def list_buildings(search: str = Query(default="", max_length=100)) -> list[Building]:
    """List buildings, optionally filtering names, abbreviations and aliases."""
    return search_buildings(get_campus_data().buildings, search)


@app.get("/api/buildings/{building_id}", response_model=Building, tags=["buildings"])
def get_building(building_id: str) -> Building:
    building = get_campus_data().by_id.get(building_id)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return building


@app.post("/api/routes", response_model=RouteResponse, tags=["routes"])
def calculate_route(request: RouteRequest) -> RouteResponse:
    data = get_campus_data()
    start = data.by_id.get(request.start_id)
    destination = data.by_id.get(request.destination_id)
    if start is None or destination is None:
        raise HTTPException(
            status_code=404, detail="Start or destination building not found"
        )
    try:
        path = data.graph.shortest_path(
            start.access_node_id, destination.access_node_id, request.algorithm
        )
    except NoRouteError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    coordinates = [
        (data.graph.nodes[node_id][1], data.graph.nodes[node_id][0])
        for node_id in path.node_ids
    ]
    if len(coordinates) == 1:
        coordinates.append(coordinates[0])
    return RouteResponse(
        start=start,
        destination=destination,
        geometry=LineStringGeometry(coordinates=coordinates),
        distance_m=round(path.distance_m, 1),
        duration_s=round(path.distance_m / data.walking_speed_mps),
        algorithm=request.algorithm,
    )
