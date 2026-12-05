import { appConfig } from '../../app/config'

export async function getHealthStatus(): Promise<Response> {
  return fetch(`${appConfig.apiBaseUrl.replace('/api/v1', '')}/health/live`, {
    headers: {
      Accept: 'application/json',
    },
  })
}
