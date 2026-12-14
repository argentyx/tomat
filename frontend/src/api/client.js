const API_BASE = import.meta.env.VITE_API_BASE || '/api'

let unauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = null
  }
}

export class ApiError extends Error {
  constructor(message, { status = 0, data = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

function messageFrom(data, status) {
  if (data && typeof data.detail === 'string') return data.detail
  if (Array.isArray(data?.detail) && data.detail[0]?.msg) return data.detail[0].msg
  if (status === 413) return 'Файл слишком большой.'
  if (status === 429) return 'Слишком много попыток. Попробуйте чуть позже.'
  if (status === 0) return 'Не удалось связаться с сервером. Проверьте подключение.'
  if (status >= 500) return 'Сервер временно недоступен. Попробуйте ещё раз.'
  return 'Не удалось выполнить запрос.'
}

export async function api(
  path,
  { method = 'GET', body, token, signal, skipAuthHandler = false } = {}
) {
  const headers = { Accept: 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`

  let payload
  if (body instanceof FormData || body instanceof URLSearchParams) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: payload,
      signal,
      credentials: 'same-origin',
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new ApiError(messageFrom(null, 0), { status: 0 })
  }

  let data = null
  if (response.status !== 204) {
    data = await response.json().catch(() => null)
  }

  if (!response.ok) {
    if (response.status === 401 && token && !skipAuthHandler) {
      unauthorizedHandler?.()
    }
    throw new ApiError(messageFrom(data, response.status), {
      status: response.status,
      data,
    })
  }

  return data
}
