import { useCallback, useEffect, useRef, useState } from 'react'
import { createSubmission, getSession } from '../services/api.js'
import { readOutbox, syncOutbox } from '../services/outbox.js'

export function useOutbox() {
  const [pending, setPending] = useState(() => readOutbox().length)
  const timer = useRef(null)

  const refresh = useCallback(async () => {
    const result = await syncOutbox(createSubmission, getSession()?.username ?? null)
    setPending(result.pending)
  }, [])

  useEffect(() => {
    refresh()
    const onOnline = () => refresh()
    window.addEventListener('online', onOnline)
    timer.current = window.setInterval(refresh, 30000)
    return () => {
      window.removeEventListener('online', onOnline)
      window.clearInterval(timer.current)
    }
  }, [refresh])

  return { pending, refresh }
}
