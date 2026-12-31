import { FiLoader, FiRotateCcw, FiSend } from 'react-icons/fi'
import { FIELDS } from '../utils/constants.js'
import Alert from './Alert.jsx'
import FormField from './FormField.jsx'

export default function PersonForm({ values, meta, errors, onChange, onSubmit, onClear, reviewed, onReviewed, saving, notice, disabled }) {
  return (
    <form className="card" noValidate onSubmit={(e) => { e.preventDefault(); onSubmit() }} aria-labelledby="form-title">
      <h2 id="form-title" className="text-base font-semibold">3. Review your details</h2>
      <p className="mt-1 text-sm text-slate-600">Every field can be edited. Nothing is saved until you submit.</p>
      <fieldset disabled={disabled || saving} className="mt-5 grid gap-4 sm:grid-cols-2">
        {FIELDS.map((field) => (
          <FormField key={field.name} field={field} value={values[field.name]} meta={meta[field.name]}
            error={errors[field.name]} onChange={onChange} />
        ))}
      </fieldset>
      <label className="mt-5 flex items-start gap-2 text-sm">
        <input type="checkbox" className="mt-0.5 size-4 accent-indigo-700" checked={reviewed} onChange={(e) => onReviewed(e.target.checked)} />
        I have checked these details and they are correct.
      </label>
      {notice && <div className="mt-4"><Alert kind={notice.kind}>{notice.text}</Alert></div>}
      <div className="mt-5 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <button type="button" className="btn-secondary" onClick={onClear} disabled={saving}><FiRotateCcw aria-hidden />Clear form</button>
        <button type="submit" className="btn-primary" disabled={!reviewed || saving || disabled}>
          {saving ? <FiLoader className="animate-spin" aria-hidden /> : <FiSend aria-hidden />}
          {saving ? 'Saving…' : 'Submit form'}
        </button>
      </div>
    </form>
  )
}
