import { ENV } from '@/config/env'
import { readStoredSession, refreshAccessToken } from '@/lib/apiClient'

function parseSseBlock(block) {
  let eventName = 'message'
  const dataLines = []

  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) {
      eventName = line.slice(6).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).trim())
    }
  }

  if (!dataLines.length) return null
  const rawData = dataLines.join('\n')
  try {
    return { event: eventName, data: JSON.parse(rawData) }
  } catch {
    return { event: eventName, data: rawData }
  }
}

export async function streamSseGet(path, { signal, onEvent }) {
  const sendRequest = async (token) =>
    fetch(`${ENV.API_URL}${path}`, {
      method: 'GET',
      headers: {
        Accept: 'text/event-stream',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      signal,
    })

  const token = readStoredSession()?.tokens?.access_token || ''
  let response = await sendRequest(token)

  if (response.status === 401) {
    try {
      const refreshed = await refreshAccessToken()
      if (refreshed) {
        response = await sendRequest(refreshed)
      }
    } catch {
      throw new Error('Session expired. Please sign in again.')
    }
  }

  if (!response.ok) {
    let detail = `Streaming failed (${response.status})`
    try {
      const errJson = await response.json()
      detail = errJson.detail || detail
    } catch {
      // Keep status message
    }
    throw new Error(detail)
  }

  if (!response.body) {
    throw new Error('Streaming response body unavailable.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() || ''

    for (const part of parts) {
      const trimmed = part.trim()
      if (!trimmed) continue
      const parsed = parseSseBlock(trimmed)
      if (parsed && onEvent) {
        onEvent(parsed.event, parsed.data)
      }
    }
  }

  if (buffer.trim()) {
    const parsed = parseSseBlock(buffer.trim())
    if (parsed && onEvent) {
      onEvent(parsed.event, parsed.data)
    }
  }
}
