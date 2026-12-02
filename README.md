# HuskyNav

HuskyNav is an **unofficial student project** for walking navigation at the University of Connecticut's Storrs campus. It searches a small directory of real buildings and finds paths across locally imported OpenStreetMap pedestrian ways. Routes are calculated in Python with Dijkstra's algorithm or A*; no directions API, account, or API key is required.

The project is designed as a readable portfolio example of geographic data processing, graph algorithms, API contracts, frontend state, and reproducible development.

## Features

- Interactive Leaflet map with 10 UConn buildings, pan/zoom, marker selection, and visible OpenStreetMap attribution.
- Partial, case-insensitive building search by name, abbreviation, or alias.
- Start/destination selection, swap and clear controls, A* or Dijkstra routing, route line and fitted viewport.
- Walking distance and estimated time, based on a configurable speed (default 1.4 m/s).
- Responsive desktop sidebar and mobile map-first panel, with loading, empty and error states.

## Stack and structure

| Part | Technology | Responsibility |
| --- | --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Leaflet/React Leaflet | Search controls and map |
| Backend | Python, FastAPI, Pydantic | Directory and route API |
| Routing | Python adjacency lists and `heapq` | Dijkstra and A* |
| Data | OpenStreetMap JSON, local graph JSON, curated building JSON | Offline route requests |
| Checks | pytest, Vitest, Ruff, ESLint, TypeScript, GitHub Actions | Automated quality gates |

See [architecture](docs/ARCHITECTURE.md) for the data flow and [data notes](docs/DATA.md) for import rules and coverage. The [implementation plan](docs/PLAN.md) records the milestone sequence.

## Run locally

Prerequisites: Python 3.9+, Node 22+, and [pnpm 11](https://pnpm.io/installation) (for a normal Node installation, `corepack enable` enables the pinned version). From the repository root, install dependencies once:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
(cd frontend && pnpm install --frozen-lockfile)
```

Then launch both servers:

```sh
bash scripts/run_local.sh
```

Keep that terminal running and open <http://127.0.0.1:5173>. Opening `frontend/index.html` or the built file directly produces a blank page because Vite's JavaScript must be served over HTTP. The FastAPI reference is at <http://127.0.0.1:8000/docs>. Vite proxies `/api` to `127.0.0.1:8000` in development. To use a separate production API origin, set `VITE_API_BASE_URL` before building. The default OSM tile URL can be changed with `VITE_TILE_URL`; keep suitable visible attribution in `VITE_TILE_ATTRIBUTION`. See [frontend/.env.example](frontend/.env.example).

The backend accepts `HUSKYNAV_CORS_ORIGINS` (comma-separated browser origins) and `HUSKYNAV_WALKING_SPEED_MPS` (positive number). Defaults are `localhost:5173`, `127.0.0.1:5173`, and 1.4 m/s. [`.env.example`](.env.example) shows the CORS format; export values in the backend process environment or start Uvicorn with `--env-file`.

## Docker

If Docker Compose is available:

```sh
docker compose up --build
```

Open <http://localhost:8080>. Nginx serves the built frontend and proxies `/api` to FastAPI. The API remains available at <http://localhost:8000>. Docker configuration is provided but could not be run in the current workspace because Docker is not installed.

## Rebuild campus data

The repository includes a generated graph and building directory, so route requests do not contact Overpass. To regenerate them from the local raw cache or download a new extract:

```sh
python scripts/import_campus_data.py
python scripts/import_campus_data.py --refresh
```

`--refresh` makes one bounded Overpass request for the defined Storrs bounding box, uses an identifying user agent, and replaces `data/cache/storrs-overpass.json` only after a valid response. The raw cache is local and Git-ignored. A fresh extract can change OSM IDs or connectivity; the import fails if a curated building access node is missing, too far from its mapped footprint, or disconnected. Review [`data/buildings_source.json`](data/buildings_source.json) against OSM and UConn before changing those links. See [data notes](docs/DATA.md) for details and limitations.
Restart the backend after rebuilding data because it caches the loaded graph in memory.

## API

| Method | Endpoint | Result |
| --- | --- | --- |
| GET | `/api/health` | API process status |
| GET | `/api/buildings` | All verified directory entries |
| GET | `/api/buildings?search=chm` | Name, abbreviation or alias matches |
| GET | `/api/buildings/{id}` | One building, or 404 |
| POST | `/api/routes` | Route between building IDs |

Route request:

```json
{"start_id":"hbl","destination_id":"su","algorithm":"astar"}
```

`algorithm` can be `astar` (default) or `dijkstra`. A successful response includes `start`, `destination`, a GeoJSON `LineString` with `[longitude, latitude]` positions, `distance_m`, `duration_s`, and `algorithm`. Invalid request fields return 422, unknown building IDs return 404, and disconnected paths return 409. API data is documented in the generated OpenAPI reference at `/docs`.

## Routing approach

The importer keeps permitted pedestrian ways and joins only consecutive, shared OSM node IDs. It does not connect lines merely because their coordinates cross. Each edge's weight is its unrounded Haversine distance in meters. Dijkstra expands the closest known node first; A* adds a straight-line Haversine estimate to the destination. That estimate cannot exceed the remaining graph distance when edges are geographic distances, so A* returns the same optimal distance while often exploring fewer nodes. Both use `heapq` priority queues. Walking duration is path distance divided by the configured walking speed.

Routes end at curated pedestrian **access nodes**, not necessarily at building doorways. The Student Union has one OSM-tagged, graph-connected main entrance. Other initial directory entries use nearby mapped footway/sidewalk nodes; their doorways have not been verified. No live user-coordinate snapping is offered.

## Benchmark

Run `python scripts/benchmark_routing.py --repeats 30` from the repository root. It loads the real graph once, runs five fixed building pairs 30 times per algorithm, records median route-call time with `perf_counter`, and checks that the two distances agree. Times exclude file loading, HTTP, and browser rendering. This measured run used the OSM snapshot dated **2026-12-02 20:47:15 UTC**, with 8,204 nodes and 18,120 directed edges, on this workspace's macOS arm64 Python 3.9.6 environment:

| Buildings | Distance | Dijkstra explored / median | A* explored / median |
| --- | ---: | ---: | ---: |
| HBL → SU | 276.2 m | 797 / 0.463 ms | 200 / 0.230 ms |
| Northwest Dining → SRC | 960.8 m | 3,787 / 2.126 ms | 839 / 1.025 ms |
| MRH → CHM | 958.7 m | 5,117 / 2.970 ms | 1,656 / 2.057 ms |
| WCB → BUSN | 434.9 m | 2,014 / 1.182 ms | 623 / 0.819 ms |
| AUST → ROWE | 574.8 m | 1,784 / 0.986 ms | 450 / 0.540 ms |

These are local measurements, not expected performance guarantees. Re-run the script on your machine or after a data refresh.

## Checks

```sh
(cd backend && python -m pytest && python -m ruff check . ../scripts)
(cd frontend && pnpm test && pnpm lint && pnpm typecheck && pnpm build)
```

The current local run passed 15 backend tests, 3 frontend tests, Ruff, ESLint, TypeScript, and the production frontend build. GitHub Actions runs the same checks on pushes and pull requests. The Docker configuration could not be exercised in this workspace.

## Data attribution, limitations, and next steps

Building names and official abbreviations were checked against the [UConn Storrs campus map (2024)](https://uconn.edu/wp-content/uploads/2024/09/11X17-PrintedMap-090424_FY2024.pdf). Building footprints, pedestrian ways, and mapped entrances come from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), licensed under the [ODbL](https://opendatacommons.org/licenses/odbl/). The app does not reproduce UConn's copyrighted map image. Tile requests use the [OSM standard tile service](https://operations.osmfoundation.org/policies/tiles/) by default, with attribution on the map; deployers should configure another provider if their traffic exceeds that service's policy.

Coverage is limited to 10 buildings and the extract's bounding box. OSM paths and access tags may be incomplete or outdated, and construction or temporary closures are not reflected. The graph includes steps, so routes are **not** claimed to be wheelchair accessible or safety verified. Distance excludes the unverified gap from most building doors to the curated access point. Future work: review more entrances and buildings, improve sidewalk/crossing coverage, add data update checks, and validate accessibility before offering specialized routes.
