import { FiCheck, FiCircle, FiLoader, FiX } from 'react-icons/fi'
import { STAGES } from '../utils/constants.js'
import Alert from './Alert.jsx'

export default function ProcessingStatus({ status, failedAt, error, warnings, onRetry }) {
  if (status === 'ready') return null
  const current = STAGES.findIndex((s) => s.key === (status === 'failed' ? failedAt : status))
  return (
    <section className="card space-y-3" aria-label="Processing status" aria-live="polite">
      <ol className="space-y-2 text-sm">
        {STAGES.map((stage, i) => {
          const done = status === 'completed' || i < current
          const active = i === current
          const Icon = done ? FiCheck : active ? (status === 'failed' ? FiX : FiLoader) : FiCircle
          return (
            <li key={stage.key} className={`flex items-center gap-2 ${done ? 'text-emerald-700' : active ? 'font-semibold' : 'text-slate-400'}`}>
              <Icon aria-hidden className={active && status !== 'failed' ? 'animate-spin' : ''} />
              {stage.label}
            </li>
          )
        })}
      </ol>
      {status === 'completed' && <Alert kind="success">Completed. Review the form before submitting.</Alert>}
      {warnings.map((w) => <Alert key={w} kind="warning">{w}</Alert>)}
      {status === 'failed' && (
        <>
          <Alert><strong>Failed.</strong> {error}</Alert>
          {onRetry && <button type="button" className="btn-secondary w-full" onClick={onRetry}>Retry this recording</button>}
        </>
      )}
    </section>
  )
}
