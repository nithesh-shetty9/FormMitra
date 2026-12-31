import { FiArrowRight, FiEdit3, FiGlobe, FiMic } from 'react-icons/fi'
import { LANGUAGES } from '../utils/constants.js'

const STEPS = [
  [FiMic, 'Speak', 'Talk naturally in your own language. No fixed sentence pattern is needed.'],
  [FiGlobe, 'Translate', 'Your speech is written down and translated into English.'],
  [FiEdit3, 'Fill', 'The English form is filled for you. You check and correct it before submitting.'],
]

export default function Home() {
  return (
    <div className="space-y-12 py-6">
      <section className="mx-auto max-w-2xl text-center">
        <h1 className="text-3xl font-bold tracking-tight sm:text-5xl">Speak your language. Fill forms in English.</h1>
        <p className="mt-4 text-lg text-slate-600">VaniForm listens to you, translates what you say and fills an English form that you stay in control of.</p>
        <a href="#/fill" className="btn-primary mt-8">Start form filling <FiArrowRight aria-hidden /></a>
        <ul className="mt-8 flex flex-wrap justify-center gap-2" aria-label="Supported languages">
          {LANGUAGES.map((l) => (
            <li key={l.code} className="rounded-full border border-slate-200 bg-white px-4 py-1.5 text-sm">
              <span lang={l.code} className="font-semibold">{l.native}</span> <span className="text-slate-500">{l.name}</span>
            </li>
          ))}
        </ul>
      </section>
      <section aria-labelledby="how">
        <h2 id="how" className="text-center text-xl font-semibold">How it works</h2>
        <ol className="mt-6 grid gap-4 md:grid-cols-3">
          {STEPS.map(([Icon, title, text], i) => (
            <li key={title} className="card">
              <Icon className="text-2xl text-indigo-700" aria-hidden />
              <h3 className="mt-3 font-semibold">{i + 1}. {title}</h3>
              <p className="mt-1 text-sm text-slate-600">{text}</p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  )
}
