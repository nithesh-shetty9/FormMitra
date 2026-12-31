import { FiAlertCircle, FiAlertTriangle, FiCheckCircle } from 'react-icons/fi'

const KINDS = {
  error: ['border-red-200 bg-red-50 text-red-800', FiAlertCircle],
  warning: ['border-amber-200 bg-amber-50 text-amber-900', FiAlertTriangle],
  success: ['border-emerald-200 bg-emerald-50 text-emerald-800', FiCheckCircle],
}

export default function Alert({ kind = 'error', children }) {
  const [style, Icon] = KINDS[kind]
  return (
    <div role={kind === 'error' ? 'alert' : 'status'} className={`flex items-start gap-2 rounded-xl border p-3 text-sm ${style}`}>
      <Icon className="mt-0.5 shrink-0" aria-hidden />
      <div>{children}</div>
    </div>
  )
}
