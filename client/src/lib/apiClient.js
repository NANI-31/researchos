import axios from 'axios'
import { ENV } from '@/config/env'

const SESSION_KEY = 'researchos_session'

export function readStoredSession() {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function writeStoredSession(session) {
  try {
    if (!session) {
      window.localStorage.removeItem(SESSION_KEY)
    } else {
      window.localStorage.setItem(SESSION_KEY, JSON.stringify(session))
    }
  } catch {
    // Ignore storage quota errors
  }
}

export const apiClient = axios.create({
  baseURL: ENV.API_URL,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export function setAuthToken(token) {
  if (token) {
    apiClient.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    delete apiClient.defaults.headers.common.Authorization
  }
}

let inFlightRefresh = null
let onUnauthorizedCallback = null

export function registerUnauthorizedHandler(handler) {
  onUnauthorizedCallback = handler
}

export async function refreshAccessToken() {
  const stored = readStoredSession()
  const refreshToken = stored?.tokens?.refresh_token
  if (!refreshToken) {
    if (onUnauthorizedCallback) onUnauthorizedCallback()
    return null
  }

  try {
    if (!inFlightRefresh) {
      inFlightRefresh = axios
        .post(`${ENV.API_URL}/auth/refresh`, { refresh_token: refreshToken }, { timeout: 60000 })
        .then((res) => {
          writeStoredSession(res.data)
          setAuthToken(res.data?.tokens?.access_token)
          return res.data
        })
        .finally(() => {
          inFlightRefresh = null
        })
    }

    const nextSession = await inFlightRefresh
    return nextSession?.tokens?.access_token || null
  } catch (err) {
    writeStoredSession(null)
    setAuthToken(null)
    if (onUnauthorizedCallback) onUnauthorizedCallback()
    throw err
  }
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const status = error.response?.status

    if (
      status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      originalRequest.url?.includes('/auth/login') ||
      originalRequest.url?.includes('/auth/register') ||
      originalRequest.url?.includes('/auth/refresh')
    ) {
      return Promise.reject(error)
    }

    originalRequest._retry = true

    try {
      const nextToken = await refreshAccessToken()
      if (!nextToken) {
        return Promise.reject(error)
      }
      originalRequest.headers.Authorization = `Bearer ${nextToken}`
      return apiClient(originalRequest)
    } catch (refreshError) {
      return Promise.reject(refreshError)
    }
  },
)
