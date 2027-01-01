const KEY = 'formmitra-submission-outbox-v1'
const RETRY_DELAYS = [1000, 2000, 4000, 8000, 30000]

export function readOutbox() {
  try {
    const value = JSON.parse(localStorage.getItem(KEY) || '[]')
    return Array.isArray(value) ? value : []
  } catch {
    return []
  }
}

function writeOutbox(items) {
  localStorage.setItem(KEY, JSON.stringify(items))
}

export function queueSubmission(payload, owner = null) {
  const items = readOutbox()
  if (!items.some((item) => item.payload.idempotency_key === payload.idempotency_key)) {
    items.push({ payload, owner, attempts: 0, nextAttemptAt: 0 })
    writeOutbox(items)
  }
  return items
}

export function removeSubmission(idempotencyKey) {
  writeOutbox(readOutbox().filter((item) => item.payload.idempotency_key !== idempotencyKey))
}

export function markRetry(idempotencyKey) {
  const items = readOutbox()
  const item = items.find((entry) => entry.payload.idempotency_key === idempotencyKey)
  if (!item) return
  item.attempts += 1
  item.nextAttemptAt = Date.now() + (RETRY_DELAYS[Math.min(item.attempts - 1, RETRY_DELAYS.length - 1)])
  writeOutbox(items)
}

export async function syncOutbox(send, owner = null) {
  if (!navigator.onLine) return { sent: 0, pending: readOutbox().length }
  let sent = 0
  for (const item of readOutbox()) {
    // Never send one person's queued form from another person's account.
    if (item.nextAttemptAt > Date.now() || (item.owner && item.owner !== owner)) continue
    try {
      await send(item.payload)
      removeSubmission(item.payload.idempotency_key)
      sent += 1
    } catch {
      markRetry(item.payload.idempotency_key)
    }
  }
  return { sent, pending: readOutbox().length }
}
