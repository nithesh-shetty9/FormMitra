import { FiMic } from 'react-icons/fi'

const LINKS = [['/', 'Home'], ['/fill', 'Fill form'], ['/submissions', 'Saved']]

export default function Header({ route }) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <a href="#/" className="flex items-center gap-2 text-lg font-bold">
          <span className="grid size-9 place-items-center rounded-xl bg-indigo-700 text-white"><FiMic aria-hidden /></span>
          VaniForm
        </a>
        <nav aria-label="Main" className="flex gap-1">
          {LINKS.map(([path, label]) => (
            <a key={path} href={`#${path}`} aria-current={route === path ? 'page' : undefined}
              className={`rounded-lg px-3 py-2 text-sm font-medium ${route === path ? 'bg-indigo-50 text-indigo-800' : 'text-slate-600 hover:bg-slate-100'}`}>
              {label}
            </a>
          ))}
        </nav>
      </div>
    </header>
  )
}
