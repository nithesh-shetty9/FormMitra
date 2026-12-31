import { useCallback, useEffect, useRef, useState } from 'react'
import { MAX_RECORDING_SECONDS } from '../utils/constants.js'

const TYPES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
const MIC_ERRORS = {
  NotAllowedError: 'Microphone access was blocked. Allow it in your browser settings and try again.',
  NotFoundError: 'No microphone was found.',
  NotReadableError: 'The microphone is being used by another application.',
}

export function useRecorder(onComplete) {
  const [isRecording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [error, setError] = useState('')
  const recorder = useRef(null)
  const timer = useRef(null)
  const starting = useRef(false)
  const discard = useRef(false)
  const complete = useRef(onComplete)
  complete.current = onComplete

  const stop = useCallback(() => {
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }, [])

  const start = useCallback(async () => {
    if (starting.current || recorder.current?.state === 'recording') return
    setError('')
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError('Recording is not supported here. Use a current browser over HTTPS or localhost.')
      return
    }
    starting.current = true
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mimeType = TYPES.find((t) => MediaRecorder.isTypeSupported(t))
      const media = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      const chunks = []
      discard.current = false
      media.ondataavailable = (e) => e.data.size && chunks.push(e.data)
      media.onstop = () => {
        clearInterval(timer.current)
        stream.getTracks().forEach((t) => t.stop())
        setRecording(false)
        if (!discard.current) complete.current(new Blob(chunks, { type: media.mimeType }))
      }
      recorder.current = media
      media.start()
      setSeconds(0)
      setRecording(true)
      const startedAt = Date.now()
      timer.current = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startedAt) / 1000)
        setSeconds(elapsed)
        if (elapsed >= MAX_RECORDING_SECONDS - 1) stop()
      }, 250)
    } catch (e) {
      setError(MIC_ERRORS[e.name] || 'Could not start recording.')
    } finally {
      starting.current = false
    }
  }, [stop])

  const cancel = useCallback(() => { discard.current = true; stop() }, [stop])
  useEffect(() => cancel, [cancel])

  return { isRecording, seconds, error, start, stop, cancel }
}
