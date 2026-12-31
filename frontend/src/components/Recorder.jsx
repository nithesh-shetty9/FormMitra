import { FiMic, FiSquare } from 'react-icons/fi'
import { LANGUAGES, MAX_RECORDING_SECONDS } from '../utils/constants.js'
import Alert from './Alert.jsx'

const clock = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`

export default function Recorder({ language, onLanguageChange, languageLocked, recorder, busy }) {
  const { isRecording, seconds, start, stop, error } = recorder
  return (
    <section className="card" aria-labelledby="record-title">
      <h2 id="record-title" className="text-base font-semibold">1. Record</h2>
      <label htmlFor="language" className="mt-4 block text-sm font-medium">Spoken language</label>
      <select id="language" className="input mt-1" value={language} onChange={(e) => onLanguageChange(e.target.value)}
        disabled={isRecording || busy || languageLocked}>
        {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.name} ({l.native})</option>)}
      </select>
      {languageLocked && <p className="mt-1 text-xs text-slate-500">Clear the form to change language.</p>}

      <div className="mt-6 flex flex-col items-center gap-3">
        <button type="button" onClick={isRecording ? stop : start} disabled={busy}
          aria-label={isRecording ? 'Stop recording' : 'Start recording'}
          className={`grid size-20 place-items-center rounded-full text-3xl text-white shadow-md transition focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-indigo-600 disabled:opacity-40 ${isRecording ? 'bg-red-600 ring-8 ring-red-100' : 'bg-indigo-700 hover:bg-indigo-800'}`}>
          {isRecording ? <FiSquare aria-hidden /> : <FiMic aria-hidden />}
        </button>
        <p className="text-2xl font-semibold tabular-nums" aria-label="Recording duration">{clock(seconds)}</p>
        <p className="text-center text-sm text-slate-600" aria-live="polite">
          {isRecording ? `Recording… tap to stop (max ${clock(MAX_RECORDING_SECONDS)})` : busy ? 'Processing your recording…' : 'Ready to record. Tap the microphone.'}
        </p>
      </div>
      {error && <div className="mt-4"><Alert>{error}</Alert></div>}
    </section>
  )
}
