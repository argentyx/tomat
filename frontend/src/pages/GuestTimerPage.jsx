import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Logo from '../components/Logo.jsx'
import { formatSeconds } from '../lib/format.js'
import { MODE_KEYS, MODES, secondsFor } from '../lib/modes.js'

const seconds = (index) => secondsFor(MODE_KEYS[index])

export default function GuestTimerPage() {
  const [mode, setMode] = useState(0)
  const [remaining, setRemaining] = useState(seconds(0))
  const [deadline, setDeadline] = useState(null)
  const [cycles, setCycles] = useState(0)
  const [message, setMessage] = useState('')

  useEffect(() => {
    document.title = 'Таймер без аккаунта — Фокус'
  }, [])

  useEffect(() => {
    if (deadline === null) return undefined
    function tick() {
      const left = Math.max(0, deadline - Date.now())
      if (left > 0) {
        setRemaining(Math.ceil(left / 1000))
        return
      }
      let nextMode = 0
      if (mode === 0) {
        const completed = cycles + 1
        setCycles(completed)
        nextMode = completed % 4 === 0 ? 2 : 1
        setMessage('Фокус завершён. Время отдохнуть.')
      } else {
        setMessage('Перерыв завершён.')
      }
      setMode(nextMode)
      setRemaining(seconds(nextMode))
      setDeadline(null)
    }
    tick()
    const timer = window.setInterval(tick, 250)
    return () => window.clearInterval(timer)
  }, [deadline, mode, cycles])

  function selectMode(index) {
    if (deadline !== null) return
    setMode(index)
    setRemaining(seconds(index))
    setMessage('')
  }

  function toggle() {
    if (deadline !== null) {
      setRemaining(Math.max(0, Math.ceil((deadline - Date.now()) / 1000)))
      setDeadline(null)
      return
    }
    setMessage('')
    setDeadline(Date.now() + remaining * 1000)
  }

  function reset() {
    setDeadline(null)
    setRemaining(seconds(mode))
    setMessage('')
  }

  const running = deadline !== null

  return (
    <div className="guest-page">
      <div className="guest-shell">
        <div className="guest-top">
          <Logo subtitle="Таймер без аккаунта" />
          <Link className="btn btn--ghost btn--sm" to="/login">
            <Icon name="chevronLeft" size={15} />
            Ко входу
          </Link>
        </div>

        <section className="guest-card panel" aria-labelledby="guest-title">
          <div className="guest-card__head">
            <p className="eyebrow">Помодоро · без сохранения</p>
            <h1 id="guest-title">Тишина. Один таймер.</h1>
            <p className="muted">
              Попробуйте фокус без аккаунта. Сессии здесь не сохраняются — для
              статистики и истории войдите в «Фокус».
            </p>
          </div>

          <div className="mode-picker" role="group" aria-label="Режим таймера">
            {MODE_KEYS.map((key, index) => {
              const item = MODES[key]
              return (
                <button
                  key={key}
                  type="button"
                  className="mode-option"
                  aria-pressed={mode === index}
                  disabled={running}
                  onClick={() => selectMode(index)}
                >
                  <span className="mode-option__minutes">{item.minutes} мин</span>
                  <span className="mode-option__label">{item.label}</span>
                </button>
              )
            })}
          </div>

          <div className="timer guest-timer">
            <div
              className="timer__value"
              role="timer"
              aria-label={`Осталось ${formatSeconds(remaining)}`}
            >
              {formatSeconds(remaining)}
            </div>
            <div
              className="progress timer__progress"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(
                (1 - remaining / seconds(mode)) * 100
              )}
            >
              <div
                className="progress__bar"
                style={{
                  width: `${Math.min(
                    100,
                    Math.max(0, (1 - remaining / seconds(mode)) * 100)
                  )}%`,
                }}
              />
            </div>
            <p className="timer__status" role="status" aria-live="polite">
              {message ||
                (running
                  ? 'Идёт сессия — не отвлекайтесь'
                  : `Завершено фокус-сессий: ${cycles}`)}
            </p>
          </div>

          <div className="guest-controls">
            <Button
              variant="primary"
              size="lg"
              icon={running ? 'pause' : 'play'}
              onClick={toggle}
              block
            >
              {running ? 'Пауза' : remaining === seconds(mode) ? 'Начать' : 'Продолжить'}
            </Button>
            <Button variant="secondary" icon="rotate" onClick={reset} disabled={!running && remaining === seconds(mode)}>
              Сбросить
            </Button>
          </div>

          <div className="guest-footer">
            <p className="field__hint">
              Это те же режимы, что и в аккаунте (
              {MODE_KEYS.map((key) => `${MODES[key].minutes} мин`).join(' / ')}
              ). Здесь таймер живёт только во вкладке.
            </p>
            <div className="guest-footer__actions">
              <Link className="btn btn--link" to="/login">
                Войти
              </Link>
              <span className="subtle">·</span>
              <Link className="btn btn--link" to="/register">
                Создать аккаунт
              </Link>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}
