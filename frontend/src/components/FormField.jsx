export default function FormField({ field, value, meta, error, onChange }) {
  const { name, label, options, multiline, wide, required, ...inputProps } = field
  const flagged = meta?.status && meta.status !== 'confident'
  const noteId = `${name}-note`
  const note = error || (flagged ? meta.note : '')
  const props = {
    id: name, name, value, onChange: (e) => onChange(name, e.target.value),
    className: `input mt-1 ${error ? 'border-red-500' : flagged ? 'border-amber-400 bg-amber-50' : ''}`,
    'aria-invalid': Boolean(error), 'aria-describedby': note ? noteId : undefined, required,
  }
  return (
    <div className={wide ? 'sm:col-span-2' : ''}>
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={name} className="text-sm font-medium">{label}{required && <span className="text-red-600"> *</span>}</label>
        {meta?.status === 'confident' && <span className="text-xs text-emerald-700">Auto-filled</span>}
        {flagged && <span className="text-xs font-medium text-amber-800">Verify</span>}
      </div>
      {options ? (
        <select {...props}>
          <option value="">Select…</option>
          {options.map((o) => <option key={o}>{o}</option>)}
        </select>
      ) : multiline ? <textarea {...props} {...inputProps} rows={2} /> : <input {...props} {...inputProps} />}
      {note && <p id={noteId} className={`mt-1 text-xs ${error ? 'text-red-700' : 'text-amber-800'}`}>{note}</p>}
    </div>
  )
}
