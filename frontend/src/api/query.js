import { API_BASE_URL } from './client'

/**
 * Send a question to the RAG backend.
 * Backend route: POST /query
 * Payload: { conversation_id: string, question: string, document_id?: string | null }
 * Streams answer chunks and returns the final sources and cache status.
 */
export async function queryDocument({
  conversation_id,
  question,
  document_id = null,
  onChunk,
}) {
  const payload = {
    conversation_id,
    question,
    document_id: document_id || null,
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}/query`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
      },
      body: JSON.stringify(payload),
    })
  } catch {
    throw new Error('Unable to connect to the backend server. Please make sure it is running on port 8000.')
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const errorMsg = data?.detail || data?.error || data?.message
      || `Request failed with status ${response.status}`
    throw new Error(typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg))
  }
  if (!response.body) {
    throw new Error('The backend did not provide a streaming response.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result = null

  const processEvent = (rawEvent) => {
    const data = rawEvent
      .split(/\r?\n/)
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trim())
      .join('\n')
    if (!data) return

    const event = JSON.parse(data)
    if (event.type === 'chunk') {
      onChunk?.(event.content)
    } else if (event.type === 'done') {
      result = { sources: event.sources, cached: event.cached }
    } else if (event.type === 'error') {
      throw new Error(event.message)
    }
  }

  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value, { stream: !done })
    const events = buffer.split(/\r?\n\r?\n/)
    buffer = events.pop()
    events.forEach(processEvent)
    if (done) break
  }

  if (buffer.trim()) processEvent(buffer)
  if (!result) {
    throw new Error('The backend stream ended before the answer was complete.')
  }
  return result
}
