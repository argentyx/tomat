import Icon from './Icon.jsx'
import { dueLabel, dueTone } from '../lib/format.js'

export default function TaskRow({
  task,
  selected,
  busy,
  onToggle,
  onSelect,
  onEdit,
  onDelete,
}) {
  const due = dueLabel(task.due_date, task.completed)
  const tone = dueTone(task.due_date, task.completed)

  return (
    <li
      className={`task-row ${selected ? 'is-selected' : ''} ${
        task.completed ? 'is-done' : ''
      }`.trim()}
      data-testid="task-row"
    >
      <button
        type="button"
        className={`task-check ${task.completed ? 'is-done' : ''}`.trim()}
        aria-label={task.completed ? 'Вернуть в работу' : 'Отметить выполненной'}
        aria-pressed={task.completed}
        disabled={busy}
        onClick={() => onToggle(task)}
        data-testid="task-toggle"
      >
        <Icon name="check" size={12} strokeWidth={2.4} />
      </button>

      <div className="task-main">
        <p className="task-title">{task.title}</p>
        <div className="task-meta">
          {due ? (
            <span className={`task-meta__due ${tone}`.trim()}>
              <Icon name="calendar" size={12} />
              {due}
            </span>
          ) : (
            <span className="task-meta__due">Без дедлайна</span>
          )}
          {selected ? (
            <>
              <span className="task-meta__sep" aria-hidden="true" />
              <span style={{ color: 'var(--accent)', fontWeight: 600 }}>
                Выбрана для фокуса
              </span>
            </>
          ) : null}
        </div>
      </div>

      <div className="task-actions">
        <button
          type="button"
          className={`task-action ${selected ? 'is-active' : ''}`.trim()}
          onClick={() => onSelect(task)}
          aria-label={selected ? 'Задача уже выбрана' : 'Выбрать для фокуса'}
          aria-pressed={selected}
          title="Выбрать для фокуса"
          disabled={task.completed}
          data-testid="task-focus"
        >
          <Icon name="target" size={15} />
        </button>
        <button
          type="button"
          className="task-action"
          onClick={() => onEdit(task)}
          aria-label="Изменить задачу"
          title="Изменить"
          data-testid="task-edit"
        >
          <Icon name="pencil" size={14} />
        </button>
        <button
          type="button"
          className="task-action task-action--danger"
          onClick={() => onDelete(task)}
          aria-label="Удалить задачу"
          title="Удалить"
          data-testid="task-delete"
        >
          <Icon name="trash" size={14} />
        </button>
      </div>
    </li>
  )
}
