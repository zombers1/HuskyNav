# HuskyNav implementation plan

## Starting point and feasibility

The repository was empty on 2026-12-02. The available shell has Python 3.9.6 and Node 24, but no `npm` or Docker on `PATH`; a bundled `pnpm` launcher exists. An approved network-enabled command reaches package registries, so dependency installation and a live OpenStreetMap import are feasible. The app will not claim to have campus routes until the real graph has been imported and validated.

The data sources are UConn's [Storrs campus map](https://uconn.edu/maps/) for official building names and abbreviations, and OpenStreetMap data through a small, cached Overpass query for pedestrian geometry. Building coordinates must be checked against the underlying OSM object and UConn's map before inclusion. OSM ways are connected only through shared node IDs. Explicit foot-access restrictions and barriers are excluded. A building is connected to a nearby walkable node only after an access point has been checked; automatic nearest-node snapping will not be used for the published directory.

## Milestones

1. **Scaffold and connectivity.** Create the FastAPI and React/Vite/TypeScript projects, local development configuration, a simple health endpoint and frontend connection state, a README, and a basic CI workflow. Run what can be run locally and record blocked checks.
2. **Real campus data.** Add a repeatable, rate-conscious OSM import script with a local cache, a documented graph format, a small verified building directory, and validation that entrances/access nodes actually connect to the graph. No synthetic data will appear in the shipped map.
3. **Routing API.** Implement Haversine distances, Dijkstra and A*, route GeoJSON, walking time, API validation and errors, and synthetic unit tests for algorithm behavior.
4. **Map and search.** Add Leaflet markers, directory autocomplete, route controls, polyline display, bounds fitting, and visible OSM attribution.
5. **Responsive quality.** Finish mobile layout, loading/empty/error states, API and frontend integration tests, and architecture documentation.
6. **Verification and delivery.** Benchmark both algorithms against the imported graph, add Docker deployment files, run tests, lint, type checks and a production build, then document actual results and remaining limitations.

All six implementation milestones are present as of 2026-12-02. Tests, lint, type checks, build, data refresh, benchmark, local HTTP integration and browser interaction checks were run. Docker files are prepared but could not be run because Docker is unavailable in this workspace. See [milestone record](MILESTONES.md).

## Technical shape

- Backend owns directory loading, graph loading, routing, and JSON API. The first milestone exposes `/api/health`; later milestones add the directory and routes.
- Frontend talks to the backend through a `/api` development proxy and an environment-configurable production API base URL.
- Local JSON/GeoJSON files are the initial data store. Loading is behind service modules so a database can replace files later.
- CI runs backend tests and frontend tests/type checks/build once dependencies are obtainable.

## Verification gates

Each milestone gets the relevant automated checks, a manual smoke check where a UI or map is involved, and a written note of checks that could not be run. Milestone 2 requires a cached real OSM extract and verified building-to-network links before any route is represented as campus navigation. Milestone 6 requires benchmark measurements from that graph; no benchmark numbers will be estimated.
