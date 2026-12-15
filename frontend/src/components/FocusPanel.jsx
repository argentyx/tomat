import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmDialog from './ConfirmDialog.jsx'
import Icon from './Icon.jsx'
import { MODES, modeIsBreak } from '../lib/modes.js'
import { formatSeconds, plural } from '../lib/format.js'

function CycleDots({ count }) {
  const cycle = count % 4
  const filled = cycle === 0 && count > 0 ? 4 : cycle
  return (
    <div
      className="timer__dots"
      aria-label={`Выполнено фокус-сессий сегодня: ${count}`}
      title={`${count} из 4 до длинного перерыва`}
    >
      {[0, 1, 2, 3].map((index) => (
        <span
          key={index}
          className={`dot ${index < filled ? 'is-done' : ''} ${
            index === filled && filled < 4 ? 'is-current' : ''
          }`.trim()}
        />
      ))}
    </div>
  )
}

export default function FocusPanel({
  timer,
  selectedTask,
  stats,
  onPickTask,
}) {
  const [confirmStop, setConfirmStop] = useState(false)
  const active = timer.active
  const mode = active?.mode || timer.mode
  const isBreak = modeIsBreak(mode)
  const running = active?.status === 'running'
  const paused = active?.status === 'paused'
  const todaySessions = stats?.today?.sessions ?? 0
  const taskTitle = active?.task_title || selectedTask?.title || null
  const displaySeconds = active ? timer.remaining : timer.planned
  const modeInfo = MODES[mode] || MODES.focus
  const breakMinutes = timer.suggestedBreak
    ? Math.max(1, Math.round(timer.suggestedBreak.seconds / 60))
    : 0

  async function stop() {
    await timer.cancel()
    setConfirmStop(false)
  }

  const statusText = timer.error
    ? timer.error
    : running
      ? isBreak
        ? 'Перерыв запущен автоматически'
        : 'Идёт фокус-сессия — не отвлекайтесь'
      : paused
        ? 'Пауза — оставшееся время сохранено'
        : timer.suggestedBreak
          ? 'Фокус завершён. Предлагаем короткий отдых.'
          : selectedTask
            ? `${modeInfo.minutes} ${plural(modeInfo.minutes, [
                'минута',
                'минуты',
                'минут',
              ])} без переключений`
            : 'Можно начать и без задачи'

  return (
    <>
      <section
        className={`focus-panel ${isBreak ? 'focus-panel--break' : ''}`.trim()}
        aria-labelledby="focus-heading"
      >
        <div className="focus-panel__head">
          <div>
            <p className="focus-panel__eyebrow" id="focus-heading">
              <Icon name={isBreak ? 'coffee' : 'target'} size={13} />
              {isBreak ? 'Отдых' : 'Работа над задачей'}
            </p>
          </div>
          <span className="focus-panel__round">Сегодня · {todaySessions}</span>
        </div>

        <div className="focus-task">
          <p className="focus-task__title">
            {taskTitle || (isBreak ? 'Перерыв от задач' : 'Свободная сессия')}
          </p>
          <div className="focus-task__actions">
            {active ? (
              <span className="subtle">
                {isBreak ? 'Таймер перерыва' : 'Таймер фокуса'}
              </span>
            ) : selectedTask ? (
              <button type="button" className="focus-task__change" onClick={onPickTask}>
                Сменить задачу
              </button>
            ) : (
              <button type="button" className="focus-task__change" onClick={onPickTask}>
                Выбрать задачу из списка
              </button>
            )}
          </div>
        </div>

        <div className="timer">
          <div
            className="timer__value"
            role="timer"
            aria-label={`Осталось ${formatSeconds(displaySeconds)}`}
            data-testid="timer-value"
          >
            {formatSeconds(displaySeconds)}
          </div>

          {!active ? (
            <div className="mode-picker" role="group" aria-label="Режим таймера">
              {Object.entries(MODES).map(([key, value]) => (
                <button
                  key={key}
                  type="button"
                  className="mode-option"
                  aria-pressed={timer.mode === key}
                  onClick={() => timer.selectMode(key)}
                >
                  <span className="mode-option__minutes">{value.minutes} мин</span>
                  <span className="mode-option__label">{value.short}</span>
                </button>
              ))}
            </div>
          ) : null}

          <div
            className="progress timer__progress"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(timer.progress * 100)}
            aria-label="Прогресс сессии"
          >
            <div
              className="progress__bar"
              style={{ width: `${Math.round(timer.progress * 100)}%` }}
            />
          </div>

          <CycleDots count={todaySessions} />
        </div>

        {timer.suggestedBreak && !active ? (
          <div
            className="alert alert--success"
            style={{ marginTop: 16, alignItems: 'center' }}
          >
            <Icon name="coffee" size={17} className="alert__icon" />
            <div className="alert__body" style={{ flex: 1 }}>
              <p className="alert__title">
                {MODES[timer.suggestedBreak.mode]?.label}
              </p>
              <p className="alert__text">
                {breakMinutes}{' '}
                {plural(breakMinutes, ['минута', 'минуты', 'минут'])}, чтобы
                восстановиться.
              </p>
            </div>
            <div style={{ display: 'flex', gap: 6 }}>
              <Button
                size="sm"
                variant="primary"
                onClick={() => timer.startBreak(timer.suggestedBreak)}
                loading={timer.busy}
              >
                Начать
              </Button>
              <button
                type="button"
                className="task-action"
                aria-label="Скрыть предложение"
                onClick={timer.dismissSuggestion}
              >
                <Icon name="x" size={15} />
              </button>
            </div>
          </div>
        ) : null}

        <div
          className={`timer__controls ${!active ? 'timer__controls--single' : ''}`.trim()}
        >
          {!active ? (
            <Button
              variant="primary"
              size="lg"
              icon={isBreak ? 'coffee' : 'play'}
              loading={timer.busy}
              onClick={() => timer.start(timer.mode).catch(() => {})}
              data-testid="timer-start"
            >
              {isBreak ? 'Начать перерыв' : 'Начать фокус'}
            </Button>
          ) : running ? (
            <>
              <Button
                variant="primary"
                icon="pause"
                onClick={timer.pause}
                loading={timer.busy}
                data-testid="timer-pause"
              >
                Пауза
              </Button>
              <Button
                variant="secondary"
                icon="stop"
                onClick={() => setConfirmStop(true)}
                disabled={timer.busy}
                aria-label="Завершить сессию"
                title="Завершить сессию"
              />
            </>
          ) : (
            <>
              <Button
                variant="primary"
                icon="play"
                onClick={timer.resume}
                loading={timer.busy}
                data-testid="timer-resume"
              >
                Продолжить
              </Button>
              <Button
                variant="secondary"
                icon="stop"
                onClick={() => setConfirmStop(true)}
                disabled={timer.busy}
                aria-label="Завершить сессию"
                title="Завершить сессию"
              />
            </>
          )}
        </div>

        <p className="timer__status" role="status">
          {statusText}
        </p>

        <div className="timer__hint">
          <Icon name="clock" size={13} />
          Таймер продолжится, даже если закрыть вкладку
        </div>
      </section>

      <ConfirmDialog
        open={confirmStop}
        title="Завершить сессию?"
        text="Сессия сохранится в истории, но не войдёт в статистику фокуса. Отменить это действие нельзя."
        confirmLabel="Завершить"
        cancelLabel="Продолжить работу"
        busy={timer.busy}
        onConfirm={stop}
        onClose={() => setConfirmStop(false)}
      />
    </>
  )
}
