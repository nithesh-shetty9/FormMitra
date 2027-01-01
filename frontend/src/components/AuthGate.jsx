import { useEffect, useState } from 'react'
import { authStatus, getSession, signIn, signOut } from '../services/api.js'
import Alert from './Alert.jsx'

export default function AuthGate({ children }) {
  const [required, setRequired] = useState(null)
  const [session, setState] = useState(getSession)
  const [form, setForm] = useState({ username: '', password: '' })
  const [error, setError] = useState('')

  useEffect(() => {
    // If the server cannot be reached, show the app; its pages report the error.
    authStatus().then((s) => setRequired(s.auth_required === true), () => setRequired(false))
    const signedOut = () => { setState(null); setRequired(true) }
    window.addEventListener('formmitra-signed-out', signedOut)
    return () => window.removeEventListener('formmitra-signed-out', signedOut)
  }, [])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    try {
      await signIn(form.username, form.password)
      setForm({ username: '', password: '' })
      setState(getSession())
    } catch (e) { setError(e.message) }
  }

  if (required === null) return <p role="status" className="p-8 text-slate-500">Loading…</p>
  if (required && !session) {
    return (
      <main className="mx-auto max-w-sm px-4 py-12">
        <form className="card space-y-4" onSubmit={submit}>
          <h1 className="text-xl font-bold">Sign in</h1>
          {['username', 'password'].map((name) => (
            <label key={name} className="block text-sm font-medium capitalize">
              {name}
              <input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" required name={name}
                type={name === 'password' ? 'password' : 'text'} autoComplete={name === 'password' ? 'current-password' : 'username'}
                value={form[name]} onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
            </label>
          ))}
          {error && <Alert>{error}</Alert>}
          <button type="submit" className="btn-primary">Sign in</button>
        </form>
      </main>
    )
  }
  return (
    <>
      {children}
      {session && (
        <p className="px-4 pb-8 text-center text-sm text-slate-500">
          Signed in as {session.username}.{' '}
          <button type="button" className="underline" onClick={() => signOut().finally(() => window.location.reload())}>Sign out</button>
        </p>
      )}
    </>
  )
}
