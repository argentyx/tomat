import { useEffect, useId, useRef, useState } from 'react'
import Button from './Button.jsx'
import Field from './Field.jsx'
import Icon from './Icon.jsx'
import Modal from './Modal.jsx'
import { toDateInputValue } from '../lib/format.js'

export default function TaskModal({ open, task, busy, error, onClose, onSubmit }) {
  const formId = useId()
  const inputRef = useRef(null)
  const [title, setTitle] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [localError, setLocalError] = useState('')

  useEffect(() => {
    if (!open) return
    setTitle(task?.title || '')
    setDueDate(toDateInputValue(task?.due_date))
    setLocalError('')
    const timer = window.setTimeout(() => {
      inputRef.current?.focus()
      if (task?.title) inputRef.current?.select()
    }, 30)
    return () => window.clearTimeout(timer)
  }, [open, task])

  function submit(event) {
    event.preventDefault()
    const cleanTitle = title.trim()
    if (!cleanTitle) {
      setLocalError('Введите название задачи')
      inputRef.current?.focus()
      return
    }
    if (cleanTitle.length > 255) {
      setLocalError('Название не длиннее 255 символов')
      return
    }
    setLocalError('')
    onSubmit({ title: cleanTitle, dueDate: dueDate || null })
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={task ? 'Изменить задачу' : 'Новая задача'}
      subtitle={
        task
          ? 'Обновите название или дедлайн — изменения сохранятся сразу.'
          : 'Одно короткое дело. Дедлайн можно добавить позже.'
      }
      labelledBy={`${formId}-heading`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Отмена
          </Button>
          <Button
            variant="primary"
            type="submit"
            form={formId}
            loading={busy}
            data-testid="task-save"
          >
            {task ? 'Сохранить' : 'Добавить задачу'}
          </Button>
        </>
      }
    >
      <form id={formId} className="stack" onSubmit={submit} noValidate>
        {error ? (
          <div className="alert alert--error" role="alert">
            <Icon name="alert" size={16} className="alert__icon" />
            <div className="alert__body">{error}</div>
          </div>
        ) : null}

        <Field
          label="Название задачи"
          htmlFor="task-title"
          error={localError}
          hint="Например: «Подготовить доклад к четвергу»"
        >
          <input
            ref={inputRef}
            id="task-title"
            data-autofocus
            className="input"
            value={title}
            onChange={(event) => {
              setTitle(event.target.value)
              if (localError) setLocalError('')
            }}
            maxLength={255}
            placeholder="Что нужно сделать?"
            autoComplete="off"
            data-testid="task-title-input"
            aria-invalid={localError ? 'true' : undefined}
          />
        </Field>

        <Field
          label="Дедлайн"
          htmlFor="task-due"
          optional
          hint="Показывается в списке и учитывается при сортировке по сроку."
        >
          <input
            id="task-due"
            type="date"
            className="input"
            value={dueDate}
            onChange={(event) => setDueDate(event.target.value)}
            data-testid="task-due-input"
          />
        </Field>
      </form>
    </Modal>
  )
}
