import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client.js'
import Button from '../components/Button.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import { EmptyState, ErrorState } from '../components/EmptyState.jsx'
import FocusPanel from '../components/FocusPanel.jsx'
import Icon from '../components/Icon.jsx'
import StatsStrip from '../components/StatsStrip.jsx'
import TaskModal from '../components/TaskModal.jsx'
import TaskRow from '../components/TaskRow.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import useFocusSession from '../hooks/useFocusSession.js'
import useStats from '../hooks/useStats.js'
import useTasks from '../hooks/useTasks.js'
import useWebSocket from '../hooks/useWebSocket.js'
import {
  firstName,
  greeting,
  longDate,
  plural,
} from '../lib/format.js'

const SELECTED_KEY = 'focus.selectedTaskId'

function readSelectedId() {
  if (typeof window === 'undefined') return null
  const raw = window.localStorage.getItem(SELECTED_KEY)
  const value = Number(raw)
  return Number.isFinite(value) && value > 0 ? value : null
}

function TaskSkeleton() {
  return (
    <>
      {[0, 1, 2, 3].map((index) => (
        <div className="task-skeleton" key={index} aria-hidden="true">
          <span className="skeleton task-skeleton__circle" />
          <div className="task-skeleton__lines">
            <span
              className="skeleton task-skeleton__line"
              style={{ width: `${72 - index * 9}%` }}
            />
            <span className="skeleton task-skeleton__line task-skeleton__line--short" />
          </div>
        </div>
      ))}
    </>
  )
}

export default function DashboardPage() {
  const { token, user } = useAuth()
  const toast = useToast()

  const [filter, setFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('created')
  const [selectedTask, setSelectedTask] = useState(null)
  const selectedIdRef = useRef(readSelectedId())
  const tasksPanelRef = useRef(null)
  const searchRef = useRef(null)

  const [editor, setEditor] = useState({ open: false, task: null })
  const [editorError, setEditorError] = useState('')
  const [saving, setSaving] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleting, setDeleting] = useState(false)
  const [clearOpen, setClearOpen] = useState(false)
  const [clearing, setClearing] = useState(false)

  const tasksState = useTasks({ token, status: filter, query, sort })
  const statsState = useStats(token)
  const timer = useFocusSession({
    token,
    selectedTask,
    onStatsRefresh: statsState.refresh,
  })

  const { tasks, loading, error } = tasksState

  const selectTask = useCallback((task) => {
    setSelectedTask(task)
    selectedIdRef.current = task?.id ?? null
    if (task) window.localStorage.setItem(SELECTED_KEY, String(task.id))
    else window.localStorage.removeItem(SELECTED_KEY)
  }, [])

  // Restore the selected task by id, even when the current filter hides it.
  useEffect(() => {
    const id = selectedIdRef.current
    if (!id || !token) return undefined
    let cancelled = false
    api(`/tasks/${id}`, { token })
      .then((task) => {
        if (!cancelled && !task.completed) {
          setSelectedTask(task)
        } else if (!cancelled) {
          selectTask(null)
        }
      })
      .catch(() => {
        if (!cancelled) selectTask(null)
      })
    return () => {
      cancelled = true
    }
  }, [token, selectTask])

  // Keep the focused task in sync with edits coming from the list / other tabs.
  useEffect(() => {
    if (!tasks || !selectedTask) return
    const updated = tasks.find((task) => task.id === selectedTask.id)
    if (updated && updated !== selectedTask) {
      setSelectedTask(updated)
      if (updated.completed) selectTask(null)
    }
  }, [tasks, selectedTask, selectTask])

  const onSocketEvent = useCallback(
    (event) => {
      if (event.type === 'tasks_changed') {
        tasksState.reload()
      } else if (event.type === 'session_changed') {
        timer.refresh()
        statsState.refresh()
      }
    },
    [tasksState, timer, statsState]
  )

  useWebSocket({ token, onEvent: onSocketEvent })

  const refreshTimer = timer.refresh
  useEffect(() => {
    function onVisible() {
      if (document.visibilityState === 'visible') {
        refreshTimer()
      }
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [refreshTimer])

  function openCreate() {
    setEditorError('')
    setEditor({ open: true, task: null })
  }

  function openEdit(task) {
    setEditorError('')
    setEditor({ open: true, task })
  }

  async function saveTask(values) {
    setSaving(true)
    setEditorError('')
    try {
      if (editor.task) {
        const updated = await tasksState.updateTask(editor.task.id, {
          title: values.title,
          due_date: values.dueDate,
        })
        if (selectedTask?.id === updated.id) setSelectedTask(updated)
        toast.push({ tone: 'success', title: 'Задача обновлена' })
      } else {
        const created = await tasksState.createTask(values)
        selectTask(created)
        toast.push({
          tone: 'success',
          title: 'Задача добавлена',
          text: 'Она выбрана для фокус-сессии.',
        })
      }
      setEditor({ open: false, task: null })
    } catch (requestError) {
      setEditorError(requestError.message)
    } finally {
      setSaving(false)
    }
  }

  async function toggleTask(task) {
    try {
      const wasSelected = selectedTask?.id === task.id
      await tasksState.toggleTask(task)
      if (!task.completed && wasSelected) {
        selectTask(null)
        toast.push({
          tone: 'info',
          title: 'Задача выполнена',
          text: 'Фокус с задачи снят — выберите следующую.',
        })
      }
      statsState.refresh()
      if (wasSelected && timer.active) {
        toast.push({
          tone: 'info',
          title: 'Задача закрыта',
          text: 'Текущая сессия останется в истории.',
        })
      }
    } catch (requestError) {
      toast.push({
        tone: 'error',
        title: 'Не удалось обновить задачу',
        text: requestError.message,
      })
    }
  }

  async function removeTask() {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await tasksState.removeTask(deleteTarget.id)
      if (selectedTask?.id === deleteTarget.id) selectTask(null)
      toast.push({ tone: 'success', title: 'Задача удалена' })
      setDeleteTarget(null)
    } catch (requestError) {
      toast.push({
        tone: 'error',
        title: 'Не удалось удалить задачу',
        text: requestError.message,
      })
    } finally {
      setDeleting(false)
    }
  }

  async function clearCompleted() {
    setClearing(true)
    try {
      const result = await tasksState.clearCompleted()
      if (selectedTask?.completed) selectTask(null)
      toast.push({
        tone: 'success',
        title: 'Выполненные задачи удалены',
        text: result.message,
      })
      setClearOpen(false)
      statsState.refresh()
    } catch (requestError) {
      toast.push({
        tone: 'error',
        title: 'Не удалось очистить список',
        text: requestError.message,
      })
    } finally {
      setClearing(false)
    }
  }

  function pickTask() {
    tasksPanelRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    if (window.matchMedia('(min-width: 721px)').matches) {
      window.setTimeout(() => searchRef.current?.focus(), 320)
    }
  }

  const activeTasks = tasks?.filter((task) => !task.completed) ?? []
  const doneTasks = tasks?.filter((task) => task.completed) ?? []
  const total = tasks?.length ?? 0
  const hasQuery = query.trim().length > 0
  const isEmpty = tasks !== null && tasks.length === 0
  const todayLabel = longDate()

  let emptyTitle = 'Пока ни одной задачи'
  let emptyText = 'Добавьте первое дело — и начните фокус-сессию, когда будете готовы.'
  if (hasQuery) {
    emptyTitle = 'Ничего не найдено'
    emptyText = 'Попробуйте изменить запрос или сбросить фильтр.'
  } else if (filter === 'active') {
    emptyTitle = 'Всё сделано'
    emptyText = 'Активных задач нет. Можно отдохнуть или добавить новое дело.'
  } else if (filter === 'completed') {
    emptyTitle = 'Нет выполненных задач'
    emptyText = 'Отмечайте сделанное в списке — оно появится здесь.'
  }

  return (
    <>
      <div className="page-head">
        <div className="page-head__main">
          <p className="eyebrow">
            {todayLabel.charAt(0).toUpperCase() + todayLabel.slice(1)}
          </p>
          <h1>{greeting()}, {firstName(user?.display_name)}.</h1>
          <p className="page-head__text">
            Сфокусируйтесь на одном деле — остальное подождёт.
          </p>
        </div>
        <div className="page-head__actions">
          <Button
            variant="primary"
            icon="plus"
            onClick={openCreate}
            data-testid="task-add"
          >
            Новая задача
          </Button>
        </div>
      </div>

      <StatsStrip stats={statsState.stats} loading={statsState.loading} />

      <div className="dashboard-grid">
        <section
          className="panel tasks-panel"
          id="tasks-panel"
          ref={tasksPanelRef}
          aria-labelledby="tasks-heading"
        >
          <div className="panel__head">
            <h2 className="panel__title" id="tasks-heading">
              Мои задачи
              <span className="panel__count">{total}</span>
            </h2>
            <div className="panel__actions">
              <Button
                variant="secondary"
                size="sm"
                icon="plus"
                onClick={openCreate}
                aria-label="Добавить задачу"
                data-testid="task-add-inline"
              >
                Добавить
              </Button>
            </div>
          </div>

          <div className="task-toolbar">
            <div
              className="segmented task-toolbar__filters"
              role="group"
              aria-label="Фильтр задач"
            >
              {[
                ['all', 'Все'],
                ['active', 'В работе'],
                ['completed', 'Готово'],
              ].map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className="segmented__item"
                  aria-pressed={filter === value}
                  onClick={() => setFilter(value)}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="task-search">
              <Icon name="search" size={14} className="input-icon" />
              <input
                ref={searchRef}
                id="task-search-input"
                className="input"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Поиск по задачам"
                aria-label="Поиск по задачам"
                data-testid="task-search"
              />
              {query ? (
                <button
                  type="button"
                  className="task-search__clear"
                  onClick={() => setQuery('')}
                  aria-label="Очистить поиск"
                >
                  <Icon name="x" size={13} />
                </button>
              ) : null}
            </div>

            <label className="task-sort">
              <span className="sr-only">Сортировка задач</span>
              <select
                className="select select--quiet"
                value={sort}
                onChange={(event) => setSort(event.target.value)}
                data-testid="task-sort"
              >
                <option value="created">Сначала новые</option>
                <option value="due">По дедлайну</option>
                <option value="title">По названию</option>
              </select>
            </label>
          </div>

          {error && tasks ? (
            <div className="alert alert--error" role="alert" style={{ margin: 16 }}>
              <Icon name="alert" size={16} className="alert__icon" />
              <div className="alert__body" style={{ flex: 1 }}>
                {error}
              </div>
              <Button size="sm" variant="ghost" onClick={tasksState.reload}>
                Повторить
              </Button>
            </div>
          ) : null}

          {loading && !tasks ? (
            <TaskSkeleton />
          ) : error && !tasks ? (
            <ErrorState
              title="Не удалось загрузить задачи"
              text={error}
              onRetry={tasksState.reload}
            />
          ) : isEmpty ? (
            <EmptyState
              icon={hasQuery ? 'search' : filter === 'active' ? 'checkCircle' : 'sparkles'}
              title={emptyTitle}
              text={emptyText}
            >
              {hasQuery ? (
                <Button variant="secondary" size="sm" onClick={() => setQuery('')}>
                  Сбросить поиск
                </Button>
              ) : filter !== 'completed' ? (
                <Button variant="primary" size="sm" icon="plus" onClick={openCreate}>
                  Новая задача
                </Button>
              ) : null}
            </EmptyState>
          ) : (
            <ul className="task-list">
              {activeTasks.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  selected={selectedTask?.id === task.id}
                  busy={tasksState.busyIds.has(task.id)}
                  onToggle={toggleTask}
                  onSelect={selectTask}
                  onEdit={openEdit}
                  onDelete={setDeleteTarget}
                />
              ))}

              {doneTasks.length > 0 && activeTasks.length > 0 ? (
                <li className="task-group-label">
                  Выполнено · {doneTasks.length}
                </li>
              ) : null}

              {doneTasks.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  selected={selectedTask?.id === task.id}
                  busy={tasksState.busyIds.has(task.id)}
                  onToggle={toggleTask}
                  onSelect={selectTask}
                  onEdit={openEdit}
                  onDelete={setDeleteTarget}
                />
              ))}
            </ul>
          )}

          {tasks && total > 0 ? (
            <div className="task-footer">
              <span>
                {activeTasks.length
                  ? `${activeTasks.length} ${plural(activeTasks.length, [
                      'задача',
                      'задачи',
                      'задач',
                    ])} в работе`
                  : 'Все задачи закрыты'}
              </span>
              {doneTasks.length > 0 && filter !== 'active' ? (
                <button
                  type="button"
                  className="task-footer__danger"
                  onClick={() => setClearOpen(true)}
                >
                  Очистить выполненные
                </button>
              ) : null}
            </div>
          ) : null}
        </section>

        <div className="focus-panel-wrap">
          <FocusPanel
            timer={timer}
            selectedTask={selectedTask}
            stats={statsState.stats}
            onPickTask={pickTask}
          />
        </div>
      </div>

      <TaskModal
        open={editor.open}
        task={editor.task}
        busy={saving}
        error={editorError}
        onClose={() => {
          if (!saving) setEditor({ open: false, task: null })
        }}
        onSubmit={saveTask}
      />

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Удалить задачу?"
        text={
          deleteTarget
            ? `«${deleteTarget.title}» будет удалена без возможности восстановления. Сессии фокуса по этой задаче останутся в истории.`
            : ''
        }
        confirmLabel="Удалить"
        busy={deleting}
        onConfirm={removeTask}
        onClose={() => setDeleteTarget(null)}
      />

      <ConfirmDialog
        open={clearOpen}
        title="Очистить выполненные?"
        text="Все выполненные задачи будут удалены. История фокус-сессий сохранится."
        confirmLabel="Удалить выполненные"
        busy={clearing}
        onConfirm={clearCompleted}
        onClose={() => setClearOpen(false)}
      />
    </>
  )
}
