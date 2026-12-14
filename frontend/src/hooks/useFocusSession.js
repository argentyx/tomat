import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client.js'
import { useToast } from '../context/ToastContext.jsx'
import { formatSeconds, minutesText } from '../lib/format.js'
import { MODES, modeIsBreak, secondsFor } from '../lib/modes.js'

function remainingFrom(session, skew) {
  if (!session) return 0
  if (session.status === 'paused') return Math.max(0, session.remaining_seconds)
  if (session.ends_at) {
    const deadline = new Date(session.ends_at).getTime() + skew
    return Math.max(0, Math.ceil((deadline - Date.now()) / 1000))
  }
  return Math.max(0, session.remaining_seconds)
}

function notifyBrowser(title, body) {
  if (typeof window === 'undefined' || !('Notification' in window)) return
  if (Notification.permission !== 'granted') return
  try {
    new Notification(title, { body, icon: '/favicon.svg', tag: 'focus-timer' })
  } catch {
    /* Notification constructor can fail in some embedded browsers. */
  }
}

export default function useFocusSession({ token, selectedTask, onStatsRefresh }) {
  const toast = useToast()
  const [active, setActive] = useState(null)
  const [mode, setMode] = useState('focus')
  const [remaining, setRemaining] = useState(secondsFor('focus'))
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [lastCompleted, setLastCompleted] = useState(null)
  const [suggestedBreak, setSuggestedBreak] = useState(null)
  const skewRef = useRef(0)
  const activeRef = useRef(null)
  const modeRef = useRef(mode)
  const selectedRef = useRef(selectedTask)
  const completingRef = useRef(false)
  const refreshStatsRef = useRef(onStatsRefresh)

  useEffect(() => {
    selectedRef.current = selectedTask
  }, [selectedTask])

  useEffect(() => {
    refreshStatsRef.current = onStatsRefresh
  }, [onStatsRefresh])

  useEffect(() => {
    modeRef.current = mode
  }, [mode])

  const applyActive = useCallback((session, skew = skewRef.current) => {
    activeRef.current = session
    setActive(session)
    if (session) {
      setMode(session.mode)
      setRemaining(remainingFrom(session, skew))
    } else {
      modeRef.current = 'focus'
      setMode('focus')
      setRemaining(secondsFor('focus'))
    }
  }, [])

  const refresh = useCallback(async () => {
    if (!token) return
    try {
      const data = await api('/sessions/active', { token })
      const skew = Date.now() - new Date(data.server_now).getTime()
      skewRef.current = skew
      applyActive(data.session, skew)
      if (data.recently_completed) {
        setLastCompleted(data.recently_completed)
        if (data.suggested_break) {
          setSuggestedBreak({
            mode: data.suggested_break,
            seconds: data.suggestion_seconds || secondsFor(data.suggested_break),
          })
          toast.push({
            tone: 'success',
            title: 'Фокус завершён',
            text: 'Можно перейти к короткому отдыху.',
          })
        }
      } else if (data.session && modeIsBreak(data.session.mode)) {
        setSuggestedBreak(null)
      }
      setError('')
    } catch (requestError) {
      if (requestError.status !== 401) setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }, [token, applyActive, toast])

  useEffect(() => {
    setLoading(true)
    refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  useEffect(() => {
    if (!active || active.status !== 'running') return undefined
    const tick = () => setRemaining(remainingFrom(active, skewRef.current))
    tick()
    const timer = window.setInterval(tick, 250)
    return () => window.clearInterval(timer)
  }, [active])

  useEffect(() => {
    document.title = active
      ? `${formatSeconds(remaining)} · ${MODES[active.mode]?.short || 'Фокус'} — Фокус`
      : 'Фокус — задачи и помодоро'
  }, [active, remaining])

  const finishSession = useCallback(
    async (session, { autoBreak = true } = {}) => {
      if (!session || completingRef.current) return
      completingRef.current = true
      setBusy(true)
      try {
        const result = await api(`/sessions/${session.id}/complete`, {
          method: 'POST',
          token,
        })
        setLastCompleted(result.session)
        applyActive(null)
        setSuggestedBreak(null)
        refreshStatsRef.current?.()

        const wasFocus = result.session.mode === 'focus'
        if (wasFocus) {
          notifyBrowser(
            'Фокус завершён',
            `Вы отработали ${minutesText(Math.round(result.session.planned_seconds / 60))}. Пора отдохнуть.`
          )
          toast.push({
            tone: 'success',
            title: 'Фокус завершён',
            text: 'Время короткого отдыха.',
          })
        } else {
          notifyBrowser('Перерыв завершён', 'Можно вернуться к работе.')
          toast.push({
            tone: 'success',
            title: 'Перерыв завершён',
            text: 'Возвращайтесь, когда будете готовы.',
          })
        }

        if (autoBreak && wasFocus && result.suggested_break) {
          const breakMode = result.suggested_break
          const seconds = result.suggestion_seconds || secondsFor(breakMode)
          try {
            const breakSession = await api('/sessions/start', {
              method: 'POST',
              token,
              body: {
                mode: breakMode,
                planned_seconds: seconds,
                task_id: session.task_id ?? null,
              },
            })
            applyActive(breakSession, skewRef.current)
            toast.push({
              tone: 'info',
              title: 'Перерыв уже идёт',
              text:
                breakMode === 'long_break'
                  ? 'После четырёх сессий — длинный отдых на 15 минут.'
                  : 'Пять минут отдыха запущены автоматически.',
            })
          } catch (breakError) {
            if (breakError.status === 409) {
              await refresh()
            } else {
              setSuggestedBreak({ mode: breakMode, seconds })
              toast.push({
                tone: 'error',
                title: 'Не удалось запустить перерыв',
                text: breakError.message,
              })
            }
          }
        }
      } catch (requestError) {
        if (requestError.status === 409) {
          await refresh()
        } else {
          setError(requestError.message)
          toast.push({
            tone: 'error',
            title: 'Не удалось завершить сессию',
            text: requestError.message,
          })
        }
      } finally {
        completingRef.current = false
        setBusy(false)
      }
    },
    [token, applyActive, refresh, toast]
  )

  useEffect(() => {
    if (!active || active.status !== 'running' || remaining > 0) return
    finishSession(active)
  }, [active, remaining, finishSession])

  const start = useCallback(
    async (nextMode = mode) => {
      setBusy(true)
      setError('')
      setSuggestedBreak(null)
      try {
        const session = await api('/sessions/start', {
          method: 'POST',
          token,
          body: {
            mode: nextMode,
            task_id: selectedRef.current?.id ?? null,
          },
        })
        skewRef.current = 0
        applyActive(session, 0)
        setMode(nextMode)
        return session
      } catch (requestError) {
        setError(requestError.message)
        if (requestError.status === 409) refresh()
        throw requestError
      } finally {
        setBusy(false)
      }
    },
    [mode, token, applyActive, refresh]
  )

  const pause = useCallback(async () => {
    if (!active) return
    setBusy(true)
    try {
      const session = await api(`/sessions/${active.id}/pause`, {
        method: 'POST',
        token,
      })
      if (session.status === 'completed') {
        applyActive(null)
        refreshStatsRef.current?.()
        toast.push({
          tone: 'success',
          title: 'Фокус завершён',
          text: 'Сессия закончилась, пока вы ставили паузу.',
        })
      } else {
        applyActive(session)
      }
    } catch (requestError) {
      setError(requestError.message)
      if (requestError.status === 409) refresh()
    } finally {
      setBusy(false)
    }
  }, [active, token, applyActive, refresh, toast])

  const resume = useCallback(async () => {
    if (!active) return
    setBusy(true)
    try {
      const session = await api(`/sessions/${active.id}/resume`, {
        method: 'POST',
        token,
      })
      applyActive(session)
    } catch (requestError) {
      setError(requestError.message)
      if (requestError.status === 409) refresh()
    } finally {
      setBusy(false)
    }
  }, [active, token, applyActive, refresh])

  const cancel = useCallback(async () => {
    if (!active) return
    setBusy(true)
    try {
      await api(`/sessions/${active.id}/cancel`, { method: 'POST', token })
      applyActive(null)
      setSuggestedBreak(null)
      refreshStatsRef.current?.()
      toast.push({
        tone: 'info',
        title: 'Сессия завершена',
        text: 'Она сохранена в истории, но не вошла в статистику фокуса.',
      })
    } catch (requestError) {
      setError(requestError.message)
      if (requestError.status === 409) refresh()
    } finally {
      setBusy(false)
    }
  }, [active, token, applyActive, refresh, toast])

  const selectMode = useCallback(
    (nextMode) => {
      if (active) return
      setMode(nextMode)
      setRemaining(secondsFor(nextMode))
      setSuggestedBreak(null)
      setError('')
    },
    [active]
  )

  const startBreak = useCallback(
    async (suggestion) => {
      if (!suggestion) return
      try {
        setBusy(true)
        const session = await api('/sessions/start', {
          method: 'POST',
          token,
          body: {
            mode: suggestion.mode,
            planned_seconds: suggestion.seconds,
            task_id: selectedRef.current?.id ?? null,
          },
        })
        setSuggestedBreak(null)
        applyActive(session, 0)
      } catch (requestError) {
        toast.push({
          tone: 'error',
          title: 'Не удалось начать перерыв',
          text: requestError.message,
        })
      } finally {
        setBusy(false)
      }
    },
    [token, applyActive, toast]
  )

  const dismissSuggestion = useCallback(() => setSuggestedBreak(null), [])

  const planned = active?.planned_seconds ?? secondsFor(mode)
  const progress = active
    ? Math.min(1, Math.max(0, 1 - remaining / Math.max(1, planned)))
    : 0

  return {
    active,
    mode,
    remaining,
    planned,
    progress,
    loading,
    busy,
    error,
    lastCompleted,
    suggestedBreak,
    start,
    pause,
    resume,
    cancel,
    selectMode,
    startBreak,
    dismissSuggestion,
    refresh,
  }
}
