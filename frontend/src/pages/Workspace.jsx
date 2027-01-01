import { useCallback, useEffect, useRef, useState } from 'react'
import PersonForm from '../components/PersonForm.jsx'
import ProcessingStatus from '../components/ProcessingStatus.jsx'
import ReadBack from '../components/ReadBack.jsx'
import Recorder from '../components/Recorder.jsx'
import TranscriptPanel from '../components/TranscriptPanel.jsx'
import { useRecorder } from '../hooks/useRecorder.js'
import { useVoiceProcessing } from '../hooks/useVoiceProcessing.js'
import { useOutbox } from '../hooks/useOutbox.js'
import { getSession, createSubmission } from '../services/api.js'
import { queueSubmission } from '../services/outbox.js'
import { emptyValues, mergeExtraction, validate } from '../utils/form.js'

const NO_TRANSCRIPT = { transcription: '', translation: '' }
const append = (a, b) => [a, b].filter(Boolean).join('\n')

export default function Workspace({ active }) {
  const [language, setLanguage] = useState('kn')
  const [form, setForm] = useState({ values: emptyValues(), meta: {} })
  const [history, setHistory] = useState(NO_TRANSCRIPT)
  const [errors, setErrors] = useState({})
  const [reviewed, setReviewed] = useState(false)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState(null)
  const edited = useRef(new Set())
  const lastBlob = useRef(null)
  const outbox = useOutbox()

  const applyResult = useCallback((result) => {
    setForm((f) => mergeExtraction(f.values, f.meta, edited.current, result.fields))
    setHistory((h) => ({
      transcription: append(h.transcription, result.transcription),
      translation: append(h.translation, result.translation),
    }))
    setReviewed(false)
  }, [])

  const voice = useVoiceProcessing(applyResult)
  const send = (blob) => { lastBlob.current = blob; setNotice(null); voice.process(blob, language) }
  const recorder = useRecorder(send)

  // Leaving the page must never leave the microphone on.
  const { cancel } = recorder
  useEffect(() => { if (!active) cancel() }, [active, cancel])

  const change = (name, value) => {
    edited.current.add(name)
    setForm((f) => ({ values: { ...f.values, [name]: value }, meta: { ...f.meta, [name]: undefined } }))
    setErrors((e) => ({ ...e, [name]: undefined }))
    setReviewed(false)
    setNotice(null)
  }

  const resetForm = () => {
    edited.current = new Set()
    lastBlob.current = null
    setForm({ values: emptyValues(), meta: {} })
    setHistory(NO_TRANSCRIPT)
    setErrors({})
    setReviewed(false)
    voice.reset()
    recorder.cancel()
  }

  const submit = async () => {
    const found = validate(form.values)
    setErrors(found)
    if (Object.keys(found).length) {
      setNotice({ kind: 'error', text: 'Please correct the highlighted fields.' })
      return
    }
    setSaving(true)
    setNotice(null)
    const payload = {
      ...form.values, original_language: language,
      original_transcription: history.transcription, english_translation: history.translation,
      idempotency_key: crypto.randomUUID(),
    }
    try {
      const saved = await createSubmission(payload)
      resetForm()
      setNotice({ kind: 'success', text: `Saved as submission #${saved.id}.` })
    } catch (error) {
      if (error.code === 'network_error' || error.code === 'timeout') {
        queueSubmission(payload, getSession()?.username ?? null)
        resetForm()
        setNotice({ kind: 'success', text: 'No connection. Your form was saved in this browser and will retry automatically.' })
        outbox.refresh()
        return
      }
      if (Array.isArray(error.details)) setErrors(Object.fromEntries(error.details.map((d) => [d.field, d.message])))
      setNotice({ kind: 'error', text: error.message })
    } finally {
      setSaving(false)
    }
  }

  const clear = () => {
    const dirty = history.transcription || Object.values(form.values).some(Boolean)
    if (!dirty || window.confirm('Clear the form and transcripts?')) { resetForm(); setNotice(null) }
  }

  // While processing, show the new text as it streams in below any earlier text.
  const transcription = voice.busy || voice.status === 'failed' ? append(history.transcription, voice.preview.transcription) : history.transcription
  const translation = voice.busy || voice.status === 'failed' ? append(history.translation, voice.preview.translation) : history.translation

  return (
    <>
      <h1 className="text-2xl font-bold">Personal information form</h1>
      <p className="mt-1 text-sm text-slate-600">You can record more than once to add missing details. Your typed edits are kept.</p>
      {outbox.pending > 0 && <p className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-900" role="status">
        {outbox.pending} form{outbox.pending === 1 ? '' : 's'} waiting to sync. Keep this page open while connectivity returns.
        Browser storage is not encrypted; use this only on a trusted device.
      </p>}
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <div className="space-y-6">
          <Recorder language={language} onLanguageChange={setLanguage} languageLocked={Boolean(history.transcription)} recorder={recorder} busy={voice.busy || saving} />
          <ProcessingStatus {...voice} onRetry={lastBlob.current ? () => send(lastBlob.current) : null} />
          <TranscriptPanel language={language} transcription={transcription} translation={translation} />
          <ReadBack language={language} text={history.transcription || voice.preview.transcription} />
        </div>
        <PersonForm values={form.values} meta={form.meta} errors={errors} onChange={change} onSubmit={submit} onClear={clear}
          reviewed={reviewed} onReviewed={setReviewed} saving={saving} notice={notice} disabled={voice.busy || recorder.isRecording} />
      </div>
    </>
  )
}
