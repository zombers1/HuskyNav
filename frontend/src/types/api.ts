export interface HealthResponse {
  status: 'ok'
  service: string
}

export type BuildingCategory = 'academic' | 'residence' | 'dining' | 'library' | 'recreation' | 'other'

export interface Building {
  id: string
  name: string
  abbreviation: string | null
  aliases: string[]
  category: BuildingCategory
  latitude: number
  longitude: number
  access_node_id: string
  access_latitude: number
  access_longitude: number
  entrance: { latitude: number; longitude: number; osm_node_id: string } | null
  source: {
    names: string
    name_url: string
    geometry: string
    access_node: string
    access: string
    osm_timestamp: string
  }
}

export type RoutingAlgorithm = 'astar' | 'dijkstra'

export interface RouteResponse {
  start: Building
  destination: Building
  geometry: { type: 'LineString'; coordinates: [number, number][] }
  distance_m: number
  duration_s: number
  algorithm: RoutingAlgorithm
}

