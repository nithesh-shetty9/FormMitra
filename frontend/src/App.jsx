import { useEffect, useState } from 'react'
import Header from './components/Header.jsx'
import Home from './pages/Home.jsx'
import Submissions from './pages/Submissions.jsx'
import Workspace from './pages/Workspace.jsx'

const readRoute = () => window.location.hash.replace('#', '') || '/'

export default function App() {
  const [route, setRoute] = useState(readRoute)

  useEffect(() => {
    const onChange = () => { setRoute(readRoute()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return (
    <div className="min-h-screen">
      <Header route={route} />
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {/* The workspace stays mounted so an unsaved form survives navigation. */}
        <div hidden={route !== '/fill'}><Workspace active={route === '/fill'} /></div>
        {route === '/submissions' && <Submissions />}
        {route !== '/fill' && route !== '/submissions' && <Home />}
      </main>
    </div>
  )
}
