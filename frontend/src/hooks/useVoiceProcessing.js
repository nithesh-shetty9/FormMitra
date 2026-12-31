import { useCallback, useRef, useState } from 'react'
import { processVoice } from '../services/api.js'

const INITIAL = { status: 'ready', failedAt: null, error: '', warnings: [] }

export function useVoiceProcessing(onResult) {
  const [state, setState] = useState(INITIAL)
  const [preview, setPreview] = useState({ transcription: '', translation: '' })
  const request = useRef(null)

  const process = useCallback(async (blob, language) => {
    const controller = new AbortController()
    request.current = controller
    let stage = 'uploading'
    setState({ ...INITIAL, status: stage })
    setPreview({ transcription: '', translation: '' })
    try {
      const result = await processVoice({
        blob, language, signal: controller.signal,
        onEvent: (event) => {
          if (event.event === 'stage') {
            stage = event.stage
            setState((s) => ({ ...s, status: stage }))
          } else if (event.event === 'transcription') {
            setPreview((p) => ({ ...p, transcription: event.text }))
          } else if (event.event === 'translation') {
            setPreview((p) => ({ ...p, translation: event.text }))
          }
        },
      })
      setState({ ...INITIAL, status: 'completed', warnings: result.warnings })
      onResult(result)
    } catch (error) {
      if (error.name !== 'AbortError') setState({ ...INITIAL, status: 'failed', failedAt: stage, error: error.message })
    }
  }, [onResult])

  const reset = useCallback(() => {
    request.current?.abort()
    setState(INITIAL)
    setPreview({ transcription: '', translation: '' })
  }, [])

  const busy = !['ready', 'completed', 'failed'].includes(state.status)
  return { ...state, preview, busy, process, reset }
}
