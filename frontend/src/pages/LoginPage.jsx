import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field, { PasswordInput } from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const nextErrors = {}
    if (!email.trim()) nextErrors.email = 'Введите email'
    if (!password) nextErrors.password = 'Введите пароль'
    setFieldErrors(nextErrors)
    setError('')
    if (Object.keys(nextErrors).length) return

    setBusy(true)
    try {
      await login(email.trim(), password)
      const from = location.state?.from
      navigate(from && from !== '/login' ? from : '/', { replace: true })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <div className="auth-card">
        <div className="auth-card__head">
          <h1>С возвращением</h1>
          <p className="auth-card__text">
            Войдите, чтобы вернуться к задачам, таймеру и своей статистике.
          </p>
        </div>

        {error ? (
          <div className="alert alert--error" role="alert" style={{ marginTop: 20 }}>
            <Icon name="alert" size={16} className="alert__icon" />
            <div className="alert__body">
              <p className="alert__title">Не удалось войти</p>
              <p className="alert__text">{error}</p>
            </div>
          </div>
        ) : null}

        <form className="auth-form" onSubmit={submit} noValidate>
          <Field label="Email" htmlFor="login-email" error={fieldErrors.email}>
            <div className="field__control">
              <Icon name="mail" size={16} className="input-icon" />
              <input
                id="login-email"
                className="input input--with-icon"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                placeholder="student@example.com"
                aria-invalid={fieldErrors.email ? 'true' : undefined}
                data-testid="login-email"
              />
            </div>
          </Field>

          <Field label="Пароль" htmlFor="login-password" error={fieldErrors.password}>
            <PasswordInput
              id="login-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              placeholder="Ваш пароль"
              aria-invalid={fieldErrors.password ? 'true' : undefined}
              data-testid="login-password"
            />
          </Field>

          <div className="auth-form__row">
            <span className="field__hint">Один аккаунт — все ваши данные.</span>
            <Link className="btn btn--link" to="/forgot">
              Забыли пароль?
            </Link>
          </div>

          <Button
            type="submit"
            variant="primary"
            size="lg"
            block
            loading={busy}
            className="auth-submit"
            data-testid="login-submit"
          >
            Войти
          </Button>
        </form>

        <div className="auth-footer">
          <span>Нет аккаунта?</span>
          <Link to="/register">Зарегистрироваться</Link>
        </div>
        <p className="guest-link">
          <Link to="/timer">Попробовать таймер без аккаунта</Link>
        </p>
      </div>
    </AuthLayout>
  )
}
