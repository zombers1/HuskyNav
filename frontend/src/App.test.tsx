import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import App from './App'
import type { Building, RouteResponse } from './types/api'

vi.mock('./components/CampusMap', () => ({ default: () => <div>Campus map</div> }))

const source = {
  names: 'UConn map',
  name_url: 'https://uconn.edu/maps/',
  geometry: 'OpenStreetMap way/1',
  access_node: 'OpenStreetMap node/1',
  access: 'Mapped footway',
  osm_timestamp: '2026-12-02T00:00:00Z',
}
const buildings: Building[] = [
  { id: 'hbl', name: 'Homer Babbidge Library', abbreviation: 'HBL', aliases: ['Babbidge'], category: 'library', latitude: 41.806, longitude: -72.251, access_node_id: '1', access_latitude: 41.806, access_longitude: -72.251, entrance: null, source },
  { id: 'su', name: 'Student Union', abbreviation: 'SU', aliases: [], category: 'other', latitude: 41.807, longitude: -72.254, access_node_id: '2', access_latitude: 41.807, access_longitude: -72.254, entrance: null, source },
]
const route: RouteResponse = {
  start: buildings[0], destination: buildings[1],
  geometry: { type: 'LineString', coordinates: [[-72.251, 41.806], [-72.254, 41.807]] },
  distance_m: 276.2, duration_s: 197, algorithm: 'astar',
}

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function response(data: unknown, ok = true) {
  return { ok, status: ok ? 200 : 409, json: async () => data }
}

async function choose(label: string, query: string, name: string) {
  const input = screen.getByRole('combobox', { name: label })
  fireEvent.change(input, { target: { value: query } })
  fireEvent.click(screen.getByRole('option', { name: new RegExp(name) }))
}

it('shows loading then the directory and a calculated route', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce(response(buildings))
    .mockResolvedValueOnce(response(route))
  vi.stubGlobal('fetch', fetchMock)
  render(<App />)

  expect(screen.getByText('Loading campus buildings…')).toBeInTheDocument()
  await screen.findByRole('combobox', { name: 'Starting point' })
  await choose('Starting point', 'hbl', 'Homer Babbidge')
  await choose('Destination', 'student', 'Student Union')
  fireEvent.click(screen.getByRole('button', { name: 'Show walking route' }))

  expect(await screen.findByText('276')).toBeInTheDocument()
  expect(screen.getByText('min estimated')).toBeInTheDocument()
  expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ start_id: 'hbl', destination_id: 'su', algorithm: 'astar' })
  fireEvent.click(screen.getByRole('button', { name: 'Clear route' }))
  expect(screen.queryByText('276')).not.toBeInTheDocument()
})

it('shows a meaningful route error', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(response(buildings))
    .mockResolvedValueOnce(response({ detail: 'No connected pedestrian route exists' }, false)))
  render(<App />)
  await screen.findByRole('combobox', { name: 'Starting point' })
  await choose('Starting point', 'HBL', 'Homer Babbidge')
  await choose('Destination', 'SU', 'Student Union')
  fireEvent.click(screen.getByRole('button', { name: 'Show walking route' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('No connected pedestrian route exists')
})

it('shows a directory error when the API is unavailable', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network unavailable')))
  render(<App />)
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Building directory unavailable'))
})
