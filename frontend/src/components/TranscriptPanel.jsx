function Block({ title, text, lang, empty }) {
  return (
    <div>
      <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase">{title}</h3>
      <p lang={lang} className={`mt-1 rounded-xl bg-slate-50 p-3 text-sm leading-relaxed whitespace-pre-line ${text ? '' : 'text-slate-400'}`}>
        {text || empty}
      </p>
    </div>
  )
}

export default function TranscriptPanel({ language, transcription, translation }) {
  return (
    <section className="card space-y-4" aria-labelledby="transcript-title">
      <h2 id="transcript-title" className="text-base font-semibold">2. What we heard</h2>
      <Block title="Your words" lang={language} text={transcription} empty="The transcription will appear here." />
      <Block title="English translation" lang="en" text={translation} empty="The translation will appear here." />
    </section>
  )
}
