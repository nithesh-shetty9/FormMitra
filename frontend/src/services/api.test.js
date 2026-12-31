import { describe, expect, it } from 'vitest'
import { emptyValues, mergeExtraction, validate } from '../utils/form.js'
import { processVoice, toApiError } from './api.js'

const blob = new Blob(['x'], { type: 'audio/webm' })
const run = (fetchImpl, onEvent) => processVoice({ blob, language: 'kn', fetchImpl, onEvent })
const streamOf = (...chunks) => new Response(new ReadableStream({
  start(c) { chunks.forEach((chunk) => c.enqueue(new TextEncoder().encode(chunk))); c.close() },
}))

describe('API error handling', () => {
  it('reports an unreachable server', async () => {
    await expect(run(() => Promise.reject(new TypeError('failed')))).rejects.toMatchObject({ code: 'network_error' })
  })
  it('uses the server error body', async () => {
    const body = JSON.stringify({ error: { code: 'model_not_ready', message: 'Model missing' } })
    await expect(run(async () => new Response(body, { status: 503 }))).rejects.toMatchObject({ code: 'model_not_ready', message: 'Model missing' })
  })
  it('handles a non-JSON error page', async () => {
    await expect(run(async () => new Response('<html>', { status: 502 }))).rejects.toMatchObject({ code: 'http_error' })
  })
  it('raises an error event sent mid-stream', async () => {
    const line = '{"event":"error","error":{"code":"no_speech","message":"No speech"}}\n'
    await expect(run(async () => streamOf(line))).rejects.toMatchObject({ code: 'no_speech' })
  })
  it('detects a truncated stream', async () => {
    await expect(run(async () => streamOf('{"event":"stage","stage":"transcribing"}\n'))).rejects.toMatchObject({ code: 'incomplete' })
  })
  it('reassembles events split across chunks', async () => {
    const seen = []
    const result = await run(async () => streamOf('{"event":"stage",', '"stage":"translating"}\n{"event":"result","data":{"ok":1}}'), (e) => seen.push(e.event))
    expect(result).toEqual({ ok: 1 })
    expect(seen).toEqual(['stage', 'result'])
  })
  it('maps axios validation errors', () => {
    const error = toApiError({ response: { status: 422, data: { error: { code: 'validation_error', message: 'Bad', details: [] } } } })
    expect(error).toMatchObject({ code: 'validation_error', message: 'Bad' })
  })
})

describe('form helpers', () => {
  it('keeps user edits and earlier values', () => {
    const values = { ...emptyValues(), city: 'Udupi', full_name: 'Typed Name' }
    const { values: next } = mergeExtraction(values, {}, new Set(['full_name']), {
      full_name: { value: 'Other', status: 'confident' }, city: { value: '', status: 'missing' },
    })
    expect(next).toMatchObject({ full_name: 'Typed Name', city: 'Udupi' })
  })
  it('validates required and malformed fields', () => {
    expect(Object.keys(validate({ ...emptyValues(), phone_number: '123', pin_code: '1' }))).toEqual(['full_name', 'phone_number', 'pin_code'])
  })
})
