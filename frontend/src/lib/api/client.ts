import { appConfig } from '../../app/config'

export async function getHealthStatus(): Promise<Response> {
  return fetch(`${appConfig.apiBaseUrl.replace('/api/v1', '')}/health/live`, {
    headers: {
      Accept: 'application/json',
    },
  })
}

export type HttpMethod = 'GET' | 'POST' | 'PATCH' | 'DELETE'

export async function apiRequest<T>(
  path: string,
  method: HttpMethod = 'GET',
  body?: unknown,
  token?: string,
): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    method,
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const error = await response.json()
      message = error.error?.message ?? message
    } catch {
      // Keep the status-based fallback when the server has no JSON error body.
    }
    throw new Error(message)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
