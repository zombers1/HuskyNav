# Milestone record — 2026-12-02

## 1. Scaffold and connectivity

Created the FastAPI entry point and health contract, React/Vite/TypeScript/Tailwind frontend, development proxy, pinned dependencies and lockfile, environment examples, CI, and project plan. `backend/app/main.py`, `frontend/src/App.tsx`, `frontend/vite.config.ts`, `.github/workflows/ci.yml`, and `docs/PLAN.md` are the key files. The health response deliberately indicates only API availability. Checks at this point: 2 backend tests, 2 frontend tests, Ruff, ESLint, TypeScript and production build passed. Run `cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload` and `cd frontend && pnpm dev`. Next limitation was the absent real graph. Suggested commit: `chore: scaffold HuskyNav frontend and API`.

## 2. Real campus data

Added `scripts/import_campus_data.py`, `backend/app/routing/graph.py`, `data/buildings_source.json`, and generated `data/buildings.json` and `data/pedestrian_graph.json`. The bounded OSM extract was cached, then independently refreshed through the importer. It contains 8,204 walkable nodes and 18,120 directed edges; 10 buildings were checked against UConn's published map directory. The importer validates each curated access node and fails on missing or disconnected links. Run `python scripts/import_campus_data.py` from the root, or add `--refresh` for a new Overpass request. Ruff passed; graph and data tests were added with milestone 3. Exact doorways remain unverified for nine entries. Suggested commit: `feat: import verified Storrs pedestrian graph and buildings`.

## 3. Routing and API

Added `backend/app/routing/search.py`, `backend/app/services/campus.py`, `backend/app/models/api.py`, the directory and route endpoints in `backend/app/main.py`, and pytest coverage in `backend/tests/`. Adjacency lists and priority queues implement Dijkstra and A* with Haversine edge weights and an admissible A* heuristic. The API sends GeoJSON lon/lat positions, estimated time, and 404/409/422 errors. At this point 12 backend tests and Ruff passed. Run `cd backend && ../.venv/bin/python -m pytest && ../.venv/bin/python -m ruff check . ../scripts`. Route endpoints are nearby curated path nodes when no connected entrance is mapped. Suggested commit: `feat: add shortest path routing and FastAPI endpoints`.

## 4. Search and map

Added `frontend/src/components/CampusMap.tsx`, `frontend/src/components/LocationPicker.tsx`, frontend API types/services, and route controls in `frontend/src/App.tsx`. Markers select buildings, the route line fits the viewport, and OSM attribution stays visible. Three Vitest UI tests, ESLint, TypeScript and production build passed. Run `cd frontend && pnpm test && pnpm lint && pnpm typecheck && pnpm build`. Search coverage is intentionally 10 buildings. Suggested commit: `feat: show campus routes on interactive map`.

## 5. Responsive quality

Finished mobile map-first layout, loading/empty/error states, keyboard autocomplete navigation, stale route-response handling, API edge-case tests, and `docs/ARCHITECTURE.md`/`docs/DATA.md`. Final local checks passed: 15 backend tests, 3 frontend tests, Ruff, ESLint, TypeScript and production build. Local HTTP through Vite's proxy returned a 276.2 m, 197 s HBL → SU route. Browser checks confirmed marker selection, route display, visible attribution, no console errors, and no horizontal overflow at a mobile viewport. Run the check commands in the README. Route quality still depends on OSM completeness and local closures. Suggested commit: `test: harden route UX and document data flow`.

## 6. Benchmark and deployment preparation

Added `scripts/benchmark_routing.py`, Dockerfiles, Nginx proxy configuration, `compose.yaml`, and the benchmark/operations sections of `README.md`. The script ran 30 repeats for each algorithm on five building pairs using the refreshed real graph; exact measurements are in the README. Run `python scripts/benchmark_routing.py --repeats 30`, or `docker compose up --build` where Docker is installed. Docker could not be run here because the executable is absent. No deployment was attempted. Suggested commit: `build: add Docker packaging and measured routing benchmark`.
