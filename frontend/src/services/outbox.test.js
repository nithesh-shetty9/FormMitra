import { beforeEach, describe, expect, it, vi } from 'vitest'
import { queueSubmission, readOutbox, removeSubmission, syncOutbox } from './outbox.js'

beforeEach(() => {
  const values = new Map()
  vi.stubGlobal('localStorage', {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  })
  vi.stubGlobal('navigator', { onLine: true })
})

describe('submission outbox', () => {
  it('deduplicates queued submissions by idempotency key', () => {
    const payload = { idempotency_key: '11111111-1111-4111-8111-111111111111', full_name: 'Ravi' }
    queueSubmission(payload)
    queueSubmission(payload)
    expect(readOutbox()).toHaveLength(1)
  })

  it('removes a submission after a successful sync', async () => {
    const payload = { idempotency_key: '22222222-2222-4222-8222-222222222222', full_name: 'Ravi' }
    queueSubmission(payload)
    const sent = []
    const result = await syncOutbox(async (item) => sent.push(item))
    expect(result).toEqual({ sent: 1, pending: 0 })
    expect(sent).toEqual([payload])
    expect(readOutbox()).toEqual([])
  })

  it('keeps a submission after a failed sync', async () => {
    const payload = { idempotency_key: '33333333-3333-4333-8333-333333333333', full_name: 'Ravi' }
    queueSubmission(payload)
    await syncOutbox(async () => { throw new Error('offline') })
    expect(readOutbox()).toHaveLength(1)
    removeSubmission(payload.idempotency_key)
  })
})
