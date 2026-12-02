# Architecture

```text
UConn published map ──► curated names and abbreviations ─┐
                                                      building directory JSON ─┐
OSM Overpass extract ─► cached raw JSON ─► import script ─┬► pedestrian graph JSON ─┤
                                                            FastAPI directory + route API
                                                                          │
                                                                          ▼
                                                           React search + Leaflet map
```

The import script makes one bounded Overpass request only when the cache is absent or `--refresh` is chosen. It selects pedestrian ways according to OSM `highway`, `foot`, and `access` tags, removes impassable barrier nodes, and connects consecutive node IDs from each permitted way. A bridge and a ground path crossing on screen stay separate unless they share a real OSM node. Every directed edge keeps its source way ID and tags and gets an unrounded Haversine meter weight. A foot-specific one-way tag affects edge direction.

The curated source file pairs official UConn building names and abbreviations with OSM building footprint IDs and manually selected pedestrian graph nodes. Import calculates footprint centroids for markers and validates each access node's existence, proximity, and reachability. A mapped doorway is stored only when OSM tags identify an entrance on that building outline and the same node belongs to the walkable graph. This is currently true for the Student Union only.

FastAPI loads generated JSON at first directory or route request and caches it in process memory. The directory service handles case-insensitive search. The routing class owns adjacency lists and both search algorithms; the API translates building IDs to graph node IDs and formats GeoJSON coordinates. The React client calls the API, manages form/loading/error state, and draws the line with Leaflet. The tile provider is configurable and independent of routing.

The JSON loader is isolated in `backend/app/services/campus.py`. A database can replace file loading later without changing the routing algorithm or API models.
