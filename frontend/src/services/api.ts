import type { Building, HealthResponse, RouteResponse, RoutingAlgorithm } from '../types/api'

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? ''

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetch(`${apiBaseUrl}/api/health`, { signal })
  if (!response.ok) {
    throw new Error(`API returned ${response.status}`)
  }
  return (await response.json()) as HealthResponse
}

export async function getBuildings(signal?: AbortSignal): Promise<Building[]> {
  const response = await fetch(`${apiBaseUrl}/api/buildings`, { signal })
  if (!response.ok) throw new Error(`Building directory unavailable (${response.status})`)
  return (await response.json()) as Building[]
}

export async function requestRoute(
  startId: string,
  destinationId: string,
  algorithm: RoutingAlgorithm,
): Promise<RouteResponse> {
  const response = await fetch(`${apiBaseUrl}/api/routes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ start_id: startId, destination_id: destinationId, algorithm }),
  })
  if (!response.ok) {
    const problem: unknown = await response.json().catch(() => null)
    const detail = typeof problem === 'object' && problem !== null && 'detail' in problem
      ? problem.detail
      : null
    throw new Error(typeof detail === 'string' ? detail : `Route unavailable (${response.status})`)
  }
  return (await response.json()) as RouteResponse
}

