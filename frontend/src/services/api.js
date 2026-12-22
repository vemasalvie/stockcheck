export class ApiError extends Error {
  constructor(message, status, details) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

export async function apiRequest(
  path,
  { method = 'GET', body, token } = {}
) {
  const headers = {
    Accept: 'application/json',
  }

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined
      ? undefined
      : JSON.stringify(body),
  })

  if (response.status === 204) {
    return null
  }

  const result = await response.json().catch(() => null)

  if (!response.ok) {
    throw new ApiError(
      result?.detail || `Request failed (${response.status})`,
      response.status,
      result
    )
  }

  if (result === null) {
    throw new Error('Expected a JSON response from the API')
  }

  return result
}
