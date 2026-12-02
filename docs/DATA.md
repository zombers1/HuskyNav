# Geographic data and validation

## Sources and snapshot

- **Names and abbreviations:** [UConn Storrs campus map, 2024-09-04](https://uconn.edu/wp-content/uploads/2024/09/11X17-PrintedMap-090424_FY2024.pdf). We use its directory text as a name reference and do not redistribute the map image.
- **Building footprints, pedestrian paths, access tags and entrance nodes:** [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via the [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API). The included extract was timestamped 2026-12-02 20:47:15 UTC.
- **License:** OSM-derived graph and directory geometry are subject to the [Open Database License](https://opendatacommons.org/licenses/odbl/). Visible map attribution is supplied by Leaflet. The standard tile server has a separate [usage policy](https://operations.osmfoundation.org/policies/tiles/).

## Import and graph format

`python scripts/import_campus_data.py --refresh` downloads highway ways, building ways and entrance nodes in `(south=41.799, west=-72.268, north=41.814, east=-72.244)`, plus referenced nodes. The request is one bounded query with an identifying User-Agent. Public Overpass servers are shared infrastructure; use the cached response for repeated builds and avoid automated frequent refreshes. `HUSKYNAV_OVERPASS_URL` can point to another appropriate Overpass instance. The raw response lives in `data/cache/storrs-overpass.json` and is not committed.

The importer outputs:

- [`data/pedestrian_graph.json`](../data/pedestrian_graph.json): `metadata`, a node map from OSM node ID to `[latitude, longitude]`, and directed edges with `source`, `target`, `distance_m`, `way_id`, and OSM `tags`.
- [`data/buildings.json`](../data/buildings.json): directory entries with centroid coordinates, category, official abbreviation when available, aliases, curated access node, optional verified mapped entrance, and source fields.
- [`data/buildings_source.json`](../data/buildings_source.json): the human-reviewed correspondence between UConn names, OSM footprint IDs and access node IDs. Edit this file to expand coverage.

Only `footway`, `path`, `pedestrian`, `steps`, `living_street` and `track` ways are normally included. `service` and `cycleway` need an explicit positive `foot` tag. Restricted `foot` or `access` values and impassable barrier nodes are excluded. Other roads are not assumed walkable. The importer does not synthesize joins where lines cross without a shared OSM node ID. Edge weights use Haversine distances and preserve unrounded values so A*'s straight-line heuristic stays admissible.

## Curated access points

The initial directory has 10 buildings from six categories. Each marker uses its OSM footprint centroid. The access node is a selected nearby OSM footway/sidewalk node in the connected pedestrian graph. The import validates it is within 80 m of the centroid and reachable from the other directory entries. Only the Student Union's selected access node is a mapped `entrance=main` node on its footprint. Other access points are **not** asserted to be doorways. For McMahon Hall and the Student Recreation Center, OSM entrance-tagged short path spurs are disconnected from the main graph; a nearby connected footway is used instead. The route line therefore starts/ends at the selected path node, and the remaining walk to the door is not included in its distance.

This choice avoids live nearest-node snapping across a wall, building, or other barrier. It does not establish that every access point is the best or accessible entrance. Before adding a building, compare its footprint and candidate path node on an OSM map or field survey, check barriers, and inspect the generated path. If a refreshed extract changes the IDs or connectivity, the importer fails and requires review instead of quietly moving a route endpoint.

## Known gaps

The bounding box does not cover every Storrs facility. Some paths are missing or disconnected in OSM. Path surface, lighting, safety, stairs, temporary closures and wheelchair suitability are not validated. The graph is a dated snapshot; serving routes does not contact Overpass. A refresh should be followed by tests and manual map review.
