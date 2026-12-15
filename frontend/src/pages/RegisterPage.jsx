import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field, { PasswordInput } from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate({ name, email, password, confirm }) {
  const errors = {}
  if (!name.trim()) errors.name = 'Как к вам обращаться?'
  if (!email.trim()) errors.email = 'Введите email'
  else if (!EMAIL_RE.test(email.trim())) errors.email = 'Похоже, в email опечатка'
  if (!password) errors.password = 'Придумайте пароль'
  else if (password.length < 8) errors.password = 'Минимум 8 символов'
  else if (new TextEncoder().encode(password).length > 72)
    errors.password = 'Пароль слишком длинный (максимум 72 байта)'
  if (confirm !== password) errors.confirm = 'Пароли не совпадают'
  return errors
}

export default function RegisterPage() {
  const { register } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [errors, setErrors] = useState({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const nextErrors = validate({ name, email, password, confirm })
    setErrors(nextErrors)
    setError('')
    if (Object.keys(nextErrors).length) return

    setBusy(true)
    try {
      await register({
        displayName: name.trim(),
        email: email.trim(),
        password,
      })
      toast.push({
        tone: 'success',
        title: 'Аккаунт создан',
        text: 'Добро пожаловать. Добавьте первую задачу.',
      })
      navigate('/', { replace: true })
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
          <h1>Создать аккаунт</h1>
          <p className="auth-card__text">
            Пара минут на настройку — и всё, что важно, будет в одном месте.
          </p>
        </div>

        {error ? (
          <div className="alert alert--error" role="alert" style={{ marginTop: 20 }}>
            <Icon name="alert" size={16} className="alert__icon" />
            <div className="alert__body">
              <p className="alert__title">Не удалось создать аккаунт</p>
              <p className="alert__text">{error}</p>
            </div>
          </div>
        ) : null}

        <form className="auth-form" onSubmit={submit} noValidate>
          <Field label="Как вас зовут" htmlFor="register-name" error={errors.name}>
            <div className="field__control">
              <Icon name="user" size={16} className="input-icon" />
              <input
                id="register-name"
                className="input input--with-icon"
                value={name}
                onChange={(event) => setName(event.target.value)}
                autoComplete="name"
                placeholder="Анна"
                maxLength={80}
                aria-invalid={errors.name ? 'true' : undefined}
                data-testid="register-name"
              />
            </div>
          </Field>

          <Field label="Email" htmlFor="register-email" error={errors.email}>
            <div className="field__control">
              <Icon name="mail" size={16} className="input-icon" />
              <input
                id="register-email"
                className="input input--with-icon"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                placeholder="student@example.com"
                aria-invalid={errors.email ? 'true' : undefined}
                data-testid="register-email"
              />
            </div>
          </Field>

          <Field
            label="Пароль"
            htmlFor="register-password"
            error={errors.password}
            hint="Минимум 8 символов. Используйте что-то, что помните только вы."
          >
            <PasswordInput
              id="register-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
              placeholder="Придумайте пароль"
              aria-invalid={errors.password ? 'true' : undefined}
              data-testid="register-password"
            />
          </Field>

          <Field label="Повторите пароль" htmlFor="register-confirm" error={errors.confirm}>
            <PasswordInput
              id="register-confirm"
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              autoComplete="new-password"
              placeholder="Ещё раз"
              aria-invalid={errors.confirm ? 'true' : undefined}
              data-testid="register-confirm"
            />
          </Field>

          <Button
            type="submit"
            variant="primary"
            size="lg"
            block
            loading={busy}
            className="auth-submit"
            data-testid="register-submit"
          >
            Зарегистрироваться
          </Button>
        </form>

        <div className="auth-footer">
          <span>Уже есть аккаунт?</span>
          <Link to="/login">Войти</Link>
        </div>
      </div>
    </AuthLayout>
  )
}
