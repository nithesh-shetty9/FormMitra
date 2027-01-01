import axios from 'axios'

export const API_BASE_URL = (import.meta.env?.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

const client = axios.create({ baseURL: `${API_BASE_URL}/api/v1`, timeout: 20000 })
const UNREACHABLE = 'Cannot reach the server. Check that the backend is running.'

const SESSION_KEY = 'formmitra-session'
let session = null
try { session = JSON.parse(globalThis.sessionStorage?.getItem(SESSION_KEY) || 'null') } catch { session = null }

export const getSession = () => session
export function setSession(value) {
  session = value
  try {
    if (value) sessionStorage.setItem(SESSION_KEY, JSON.stringify(value))
    else sessionStorage.removeItem(SESSION_KEY)
  } catch { /* storage unavailable: stay signed in for this page only */ }
}
const authHeader = () => (session ? { Authorization: `Bearer ${session.token}` } : {})
function expired() {
  setSession(null)
  globalThis.dispatchEvent?.(new Event('formmitra-signed-out'))
}

client.interceptors.request.use((config) => {
  Object.assign(config.headers, authHeader())
  return config
})
client.interceptors.response.use(undefined, (error) => {
  if (error?.response?.status === 401 && session) expired()
  return Promise.reject(error)
})

export class ApiError extends Error {
  constructor(message, code = 'unknown', details = null) {
    super(message)
    this.code = code
    this.details = details
  }
}

export function toApiError(error) {
  if (error instanceof ApiError) return error
  const body = error?.response?.data?.error
  if (body) return new ApiError(body.message, body.code, body.details)
  if (error?.code === 'ECONNABORTED' || error?.name === 'TimeoutError') return new ApiError('The server took too long to respond.', 'timeout')
  if (error?.response) return new ApiError(`Request failed (${error.response.status}).`, 'http_error')
  return new ApiError(UNREACHABLE, 'network_error')
}

const call = async (request) => {
  try { return (await request).data } catch (error) { throw toApiError(error) }
}

export const authStatus = () => call(client.get('/auth/status'))
export async function signIn(username, password) {
  const data = await call(client.post('/auth/login', { username, password }))
  setSession({ token: data.token, username: data.username })
}
export async function signOut() {
  try { await call(client.post('/auth/logout', {})) } finally { setSession(null) }
}

export const createSubmission = (data) => call(client.post('/submissions', {
  idempotency_key: data.idempotency_key || crypto.randomUUID(),
  ...data,
}))
export const listSubmissions = () => call(client.get('/submissions', { params: { limit: 50 } }))
export const deleteSubmission = (id) => call(client.delete(`/submissions/${id}`))

/** Send audio and report progress from the newline-delimited JSON response. */
export async function processVoice({ blob, language, onEvent, signal, fetchImpl = fetch }) {
  const form = new FormData()
  const extension = blob.type.includes('mp4') ? 'mp4' : blob.type.includes('ogg') ? 'ogg' : 'webm'
  form.append('audio', blob, `recording.${extension}`)
  form.append('language', language)
  form.append('form_type', 'personal_information')

  let response
  try {
    response = await fetchImpl(`${API_BASE_URL}/api/v1/voice/process?stream=true`, { method: 'POST', body: form, signal, headers: authHeader() })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError(UNREACHABLE, 'network_error')
  }
  if (!response.ok) {
    if (response.status === 401 && session) expired()
    const body = await response.json().catch(() => null)
    throw new ApiError(body?.error?.message || `Request failed (${response.status}).`, body?.error?.code || 'http_error')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result = null
  const handle = (line) => {
    if (!line.trim()) return
    const event = JSON.parse(line)
    if (event.event === 'error') throw new ApiError(event.error.message, event.error.code)
    if (event.event === 'result') result = event.data
    onEvent?.(event)
  }
  try {
    for (;;) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const lines = buffer.split('\n')
      buffer = lines.pop()
      lines.forEach(handle)
      if (done) break
    }
    handle(buffer)
  } catch (error) {
    if (error instanceof ApiError || error.name === 'AbortError') throw error
    throw new ApiError('The connection was interrupted during processing.', 'stream_error')
  }
  if (!result) throw new ApiError('The server stopped before finishing. Please try again.', 'incomplete')
  return result
}
