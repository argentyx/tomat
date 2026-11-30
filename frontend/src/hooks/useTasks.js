import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client.js'

export default function useTasks({ token, status = 'all', query = '', sort = 'created' }) {
  const [tasks, setTasks] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [busyIds, setBusyIds] = useState(() => new Set())
  const abortRef = useRef(null)

  const params = new URLSearchParams()
  params.set('status', status)
  if (query.trim()) params.set('q', query.trim())
  params.set('sort', sort)
  const queryString = params.toString()

  const load = useCallback(
    async ({ quiet = false, signal } = {}) => {
      if (!token) return
      if (!quiet) setLoading(true)
      try {
        const data = await api(`/tasks?${queryString}`, { token, signal })
        setTasks(data)
        setError('')
      } catch (requestError) {
        if (requestError?.name === 'AbortError') return
        if (!quiet) setError(requestError.message)
      } finally {
        if (!signal?.aborted) setLoading(false)
      }
    },
    [token, queryString]
  )

  useEffect(() => {
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    const timer = setTimeout(
      () => load({ quiet: tasks !== null, signal: controller.signal }),
      tasks === null ? 0 : 220
    )
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
    // tasks is intentionally read to pick the first-load skeleton behaviour only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [load])

  const reload = useCallback(() => setRefreshKey((value) => value + 1), [])
  useEffect(() => {
    if (refreshKey === 0) return
    load({ quiet: true })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refreshKey])

  const markBusy = useCallback((id, busy) => {
    setBusyIds((current) => {
      const next = new Set(current)
      if (busy) next.add(id)
      else next.delete(id)
      return next
    })
  }, [])

  const createTask = useCallback(
    async ({ title, dueDate }) => {
      const created = await api('/tasks', {
        method: 'POST',
        token,
        body: { title, due_date: dueDate || null },
      })
      await load({ quiet: true })
      return created
    },
    [token, load]
  )

  const updateTask = useCallback(
    async (id, payload) => {
      markBusy(id, true)
      try {
        const updated = await api(`/tasks/${id}`, {
          method: 'PATCH',
          token,
          body: payload,
        })
        await load({ quiet: true })
        return updated
      } finally {
        markBusy(id, false)
      }
    },
    [token, load, markBusy]
  )

  const toggleTask = useCallback(
    async (task) => {
      const nextCompleted = !task.completed
      markBusy(task.id, true)
      setTasks((current) =>
        current
          ? current.map((item) =>
              item.id === task.id ? { ...item, completed: nextCompleted } : item
            )
          : current
      )
      try {
        const updated = await api(`/tasks/${task.id}`, {
          method: 'PATCH',
          token,
          body: { completed: nextCompleted },
        })
        await load({ quiet: true })
        return updated
      } catch (requestError) {
        await load({ quiet: true })
        throw requestError
      } finally {
        markBusy(task.id, false)
      }
    },
    [token, load, markBusy]
  )

  const removeTask = useCallback(
    async (id) => {
      markBusy(id, true)
      try {
        await api(`/tasks/${id}`, { method: 'DELETE', token })
        await load({ quiet: true })
      } finally {
        markBusy(id, false)
      }
    },
    [token, load, markBusy]
  )

  const clearCompleted = useCallback(async () => {
    const result = await api('/tasks/completed', { method: 'DELETE', token })
    await load({ quiet: true })
    return result
  }, [token, load])

  return {
    tasks,
    loading,
    error,
    busyIds,
    reload,
    createTask,
    updateTask,
    toggleTask,
    removeTask,
    clearCompleted,
  }
}
