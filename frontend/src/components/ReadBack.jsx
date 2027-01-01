import { useState } from 'react'
import { FiVolume2 } from 'react-icons/fi'

const LANGUAGE_TAGS = { kn: 'kn-IN', te: 'te-IN', ta: 'ta-IN', ml: 'ml-IN' }

export default function ReadBack({ language, text }) {
  const [spoken, setSpoken] = useState(false)
  const supported = 'speechSynthesis' in window

  const speak = () => {
    if (!supported || !text) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = LANGUAGE_TAGS[language] || 'en-IN'
    utterance.onend = () => setSpoken(true)
    window.speechSynthesis.speak(utterance)
  }

  return (
    <section className="card" aria-labelledby="readback-title">
      <h2 id="readback-title" className="text-base font-semibold">Confirm in your language</h2>
      <p className="mt-1 text-sm text-slate-600">Listen to the detected details before submitting.</p>
      <button type="button" className="btn-secondary mt-4" onClick={speak} disabled={!supported || !text}>
        <FiVolume2 aria-hidden /> Read back
      </button>
      {!supported && <p className="mt-2 text-xs text-amber-800">Speech synthesis is unavailable in this browser.</p>}
      {spoken && <p className="mt-2 text-xs text-slate-500" role="status">Read-back finished. Please confirm or edit the form.</p>}
    </section>
  )
}
