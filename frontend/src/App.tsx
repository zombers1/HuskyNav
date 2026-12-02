import { useEffect, useRef, useState } from 'react'
import CampusMap from './components/CampusMap'
import LocationPicker from './components/LocationPicker'
import { getBuildings, requestRoute } from './services/api'
import type { Building, RouteResponse, RoutingAlgorithm } from './types/api'

function App() {
  const [buildings, setBuildings] = useState<Building[]>([])
  const [directoryLoading, setDirectoryLoading] = useState(true)
  const [directoryError, setDirectoryError] = useState('')
  const [start, setStart] = useState<Building | null>(null)
  const [destination, setDestination] = useState<Building | null>(null)
  const [activeField, setActiveField] = useState<'start' | 'destination'>('start')
  const [algorithm, setAlgorithm] = useState<RoutingAlgorithm>('astar')
  const [route, setRoute] = useState<RouteResponse | null>(null)
  const [routeLoading, setRouteLoading] = useState(false)
  const [routeError, setRouteError] = useState('')
  const routeRequestVersion = useRef(0)

  useEffect(() => {
    const controller = new AbortController()
    getBuildings(controller.signal)
      .then(setBuildings)
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === 'AbortError') return
        setDirectoryError('Building directory unavailable. Start the API and refresh the page.')
      })
      .finally(() => { if (!controller.signal.aborted) setDirectoryLoading(false) })
    return () => controller.abort()
  }, [])

  function changeStart(building: Building | null) {
    routeRequestVersion.current += 1
    setStart(building)
    setRoute(null)
    setRouteLoading(false)
    setRouteError('')
    if (building) setActiveField('destination')
  }

  function changeDestination(building: Building | null) {
    routeRequestVersion.current += 1
    setDestination(building)
    setRoute(null)
    setRouteLoading(false)
    setRouteError('')
  }

  function selectFromMap(building: Building, field = activeField) {
    if (field === 'start') changeStart(building)
    else changeDestination(building)
  }

  async function calculate() {
    if (!start || !destination) return
    const version = ++routeRequestVersion.current
    setRoute(null)
    setRouteError('')
    setRouteLoading(true)
    try {
      const result = await requestRoute(start.id, destination.id, algorithm)
      if (routeRequestVersion.current === version) setRoute(result)
    } catch (error) {
      if (routeRequestVersion.current === version) setRouteError(error instanceof Error ? error.message : 'Could not calculate a route.')
    } finally {
      if (routeRequestVersion.current === version) setRouteLoading(false)
    }
  }

  function clear() {
    routeRequestVersion.current += 1
    setStart(null)
    setDestination(null)
    setRoute(null)
    setRouteLoading(false)
    setRouteError('')
    setActiveField('start')
  }

  return (
    <div className="flex min-h-screen flex-col bg-husky-paper text-slate-900">
      <header className="z-[500] flex h-[72px] shrink-0 items-center justify-between bg-husky-navy px-5 text-white lg:px-8">
        <div className="flex items-center gap-3">
          <span className="flex size-9 items-center justify-center rounded-lg border border-white/40 text-lg font-bold" aria-hidden="true">H</span>
          <div>
            <p className="text-lg font-bold tracking-tight">HuskyNav</p>
            <p className="text-[11px] text-slate-200">UConn Storrs campus navigator</p>
          </div>
        </div>
        <span className="text-right text-[11px] leading-4 text-slate-200">Unofficial<br />student project</span>
      </header>

      <main className="flex min-h-0 flex-1 flex-col lg:grid lg:h-[calc(100vh-72px)] lg:grid-cols-[390px_minmax(0,1fr)]">
        <section className="relative order-1 h-[49vh] min-h-[300px] bg-slate-200 lg:order-2 lg:h-full" aria-label="Map">
          <CampusMap buildings={buildings} start={start} destination={destination} route={route} onSelect={selectFromMap} />
          <div className="pointer-events-none absolute left-4 top-4 z-[400] rounded-md bg-white/95 px-3 py-2 text-xs font-medium text-slate-700 shadow-sm">
            Select a marker to set {activeField === 'start' ? 'your start' : 'your destination'}
          </div>
        </section>

        <section className="order-2 rounded-t-2xl border-t border-slate-200 bg-white px-5 py-6 shadow-[0_-4px_20px_rgba(0,0,0,0.06)] lg:order-1 lg:overflow-y-auto lg:rounded-none lg:border-r lg:border-t-0 lg:px-7 lg:py-8 lg:shadow-none" aria-labelledby="plan-title">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-husky-blue">Walking directions</p>
          <h1 id="plan-title" className="mt-2 text-2xl font-semibold tracking-tight">Plan your route</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600">Choose two campus buildings, or tap their markers on the map.</p>

          {directoryLoading && <p role="status" className="mt-7 text-sm text-slate-600">Loading campus buildings…</p>}
          {directoryError && <p role="alert" className="mt-7 rounded-lg bg-red-50 p-4 text-sm text-red-800">{directoryError}</p>}
          {!directoryLoading && !directoryError && buildings.length === 0 && <p className="mt-7 text-sm text-slate-600">No buildings are available yet.</p>}

          {!directoryLoading && !directoryError && buildings.length > 0 && (
            <div className="mt-7 space-y-4">
              <LocationPicker label="Starting point" placeholder="Search a building or abbreviation" buildings={buildings} selected={start} onSelect={changeStart} onFocus={() => setActiveField('start')} />
              <button
                type="button"
                onClick={() => { routeRequestVersion.current += 1; setStart(destination); setDestination(start); setRoute(null); setRouteLoading(false); setRouteError('') }}
                aria-label="Swap starting point and destination"
                className="ml-auto flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-medium text-husky-blue hover:bg-husky-paper focus-visible:outline focus-visible:outline-2 focus-visible:outline-husky-blue"
              >
                <span aria-hidden="true">⇅</span> Swap locations
              </button>
              <LocationPicker label="Destination" placeholder="Search a building or abbreviation" buildings={buildings} selected={destination} onSelect={changeDestination} onFocus={() => setActiveField('destination')} />
              <div>
                <label htmlFor="algorithm" className="mb-2 block text-sm font-semibold text-slate-800">Routing algorithm</label>
                <select id="algorithm" value={algorithm} onChange={(event) => { routeRequestVersion.current += 1; setAlgorithm(event.target.value as RoutingAlgorithm); setRoute(null); setRouteLoading(false) }} className="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-husky-blue focus:outline-none focus:ring-2 focus:ring-husky-blue/20">
                  <option value="astar">A* search</option>
                  <option value="dijkstra">Dijkstra</option>
                </select>
              </div>
              <button type="button" onClick={calculate} disabled={!start || !destination || routeLoading} className="min-h-12 w-full rounded-lg bg-husky-navy px-4 text-sm font-semibold text-white hover:bg-husky-blue focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-husky-blue disabled:cursor-not-allowed disabled:bg-slate-300">
                {routeLoading ? 'Calculating route…' : 'Show walking route'}
              </button>
              {(start || destination || route) && <button type="button" onClick={clear} className="min-h-11 w-full rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-husky-paper">Clear route</button>}
              {routeError && <p role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-800">{routeError}</p>}
              {route && (
                <section aria-label="Route summary" className="rounded-lg border border-slate-200 bg-husky-paper p-5">
                  <p className="text-xs font-semibold uppercase tracking-widest text-husky-blue">Walking route</p>
                  <p className="mt-2 text-base font-semibold">{route.start.name} → {route.destination.name}</p>
                  <div className="mt-4 flex gap-8">
                    <div><p className="text-2xl font-semibold">{route.distance_m < 1000 ? Math.round(route.distance_m) : (route.distance_m / 1000).toFixed(2)}</p><p className="text-xs text-slate-600">{route.distance_m < 1000 ? 'meters' : 'kilometers'}</p></div>
                    <div><p className="text-2xl font-semibold">{Math.max(1, Math.round(route.duration_s / 60))}</p><p className="text-xs text-slate-600">min estimated</p></div>
                  </div>
                  <p className="mt-4 text-xs leading-5 text-slate-600">Routes begin and end at mapped pedestrian access points. Entrances and accessibility are not verified for every building.</p>
                </section>
              )}
            </div>
          )}
          <p className="mt-8 border-t border-slate-200 pt-4 text-xs leading-5 text-slate-500">Path data © OpenStreetMap contributors. Walking times are estimates. Check local signs and closures.</p>
        </section>
      </main>
    </div>
  )
}

export default App
