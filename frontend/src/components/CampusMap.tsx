import { useEffect } from 'react'
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, useMap } from 'react-leaflet'
import type { LatLngExpression } from 'leaflet'
import type { Building, RouteResponse } from '../types/api'
import 'leaflet/dist/leaflet.css'

const campusCenter: LatLngExpression = [41.80711, -72.254728] // OSM Student Union footprint centroid
const tileUrl = import.meta.env.VITE_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const tileAttribution = import.meta.env.VITE_TILE_ATTRIBUTION || '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'

interface Props {
  buildings: Building[]
  start: Building | null
  destination: Building | null
  route: RouteResponse | null
  onSelect: (building: Building, field?: 'start' | 'destination') => void
}

function RouteViewport({ route }: { route: RouteResponse | null }) {
  const map = useMap()
  useEffect(() => {
    map.invalidateSize()
    if (!route) return
    const positions = route.geometry.coordinates.map(([lon, lat]): [number, number] => [lat, lon])
    map.fitBounds(positions, { padding: [32, 32], maxZoom: 17 })
  }, [map, route])
  return null
}

export default function CampusMap({ buildings, start, destination, route, onSelect }: Props) {
  const positions = route?.geometry.coordinates.map(([lon, lat]): [number, number] => [lat, lon])
  return (
    <div className="h-full w-full" aria-label="Interactive Storrs campus map">
      <MapContainer center={campusCenter} zoom={16} minZoom={13} scrollWheelZoom className="h-full w-full" zoomControl={false}>
        <TileLayer url={tileUrl} attribution={tileAttribution} />
        <RouteViewport route={route} />
        {buildings.map((building) => {
          const isStart = start?.id === building.id
          const isDestination = destination?.id === building.id
          return (
            <CircleMarker
              key={building.id}
              center={[building.latitude, building.longitude]}
              radius={isStart || isDestination ? 10 : 7}
              pathOptions={{
                color: isStart ? '#0b6b4b' : isDestination ? '#bf4d1e' : '#092b4c',
                fillColor: isStart ? '#0b6b4b' : isDestination ? '#bf4d1e' : '#ffffff',
                fillOpacity: 1,
                weight: 2.5,
              }}
              eventHandlers={{ click: () => onSelect(building) }}
            >
              <Popup>
                <div className="min-w-40">
                  <p className="mb-2 text-sm font-semibold">{building.name}</p>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => onSelect(building, 'start')} className="rounded bg-husky-navy px-2 py-1 text-xs text-white">Set start</button>
                    <button type="button" onClick={() => onSelect(building, 'destination')} className="rounded bg-husky-blue px-2 py-1 text-xs text-white">Set end</button>
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          )
        })}
        {positions && <Polyline positions={positions} pathOptions={{ color: '#155e9b', weight: 6, opacity: 0.95 }} />}
      </MapContainer>
    </div>
  )
}
