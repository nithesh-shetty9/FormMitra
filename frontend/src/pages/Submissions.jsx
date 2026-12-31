import { useCallback, useEffect, useState } from 'react'
import { FiTrash2 } from 'react-icons/fi'
import Alert from '../components/Alert.jsx'
import { deleteSubmission, listSubmissions } from '../services/api.js'
import { FIELDS, LANGUAGES } from '../utils/constants.js'

export default function Submissions() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setError('')
    try { setData(await listSubmissions()) } catch (e) { setError(e.message) }
  }, [])
  useEffect(() => { load() }, [load])

  const remove = async (id) => {
    if (!window.confirm(`Delete submission #${id}?`)) return
    try { await deleteSubmission(id); await load() } catch (e) { setError(e.message) }
  }

  return (
    <>
      <h1 className="text-2xl font-bold">Saved submissions</h1>
      <div className="mt-6 space-y-4">
        {error && <Alert>{error} <button type="button" className="underline" onClick={load}>Retry</button></Alert>}
        {!data && !error && <p role="status" className="text-slate-500">Loading…</p>}
        {data?.items.length === 0 && <p className="card text-slate-600">Nothing saved yet. <a className="text-indigo-700 underline" href="#/fill">Fill a form</a>.</p>}
        {data?.items.map((item) => (
          <article key={item.id} className="card">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="font-semibold">{item.full_name}</h2>
                <p className="text-xs text-slate-500">#{item.id} · {LANGUAGES.find((l) => l.code === item.original_language)?.name} · {new Date(item.created_at).toLocaleString()}</p>
              </div>
              <button type="button" className="btn-secondary" onClick={() => remove(item.id)} aria-label={`Delete submission ${item.id}`}><FiTrash2 aria-hidden /></button>
            </div>
            <details className="mt-3 text-sm">
              <summary className="cursor-pointer text-indigo-700">Details</summary>
              <dl className="mt-3 grid gap-3 sm:grid-cols-2">
                {[...FIELDS, { name: 'original_transcription', label: 'Original words' }, { name: 'english_translation', label: 'English translation' }].map((f) => (
                  <div key={f.name}><dt className="text-slate-500">{f.label}</dt><dd className="break-words whitespace-pre-line">{item[f.name] || '—'}</dd></div>
                ))}
              </dl>
            </details>
          </article>
        ))}
        {data && data.total > data.items.length && <p className="text-sm text-slate-500">Showing the latest {data.items.length} of {data.total}.</p>}
      </div>
    </>
  )
}
