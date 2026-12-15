import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field, { PasswordInput } from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'

export default function ResetPasswordPage() {
  const [params] = useSearchParams()
  const [email, setEmail] = useState(params.get('email') || '')
  const [code, setCode] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [errors, setErrors] = useState({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const nextErrors = {}
    if (!email.trim()) nextErrors.email = 'Укажите email'
    if (!code.trim()) nextErrors.code = 'Введите код из письма'
    else if (!/^\d{6}$/.test(code.trim())) nextErrors.code = 'Код — 6 цифр'
    if (!password) nextErrors.password = 'Придумайте новый пароль'
    else if (password.length < 8) nextErrors.password = 'Минимум 8 символов'
    else if (new TextEncoder().encode(password).length > 72)
      nextErrors.password = 'Пароль слишком длинный (максимум 72 байта)'
    if (confirm !== password) nextErrors.confirm = 'Пароли не совпадают'
    setErrors(nextErrors)
    setError('')
    if (Object.keys(nextErrors).length) return

    setBusy(true)
    try {
      await api('/auth/reset-password', {
        method: 'POST',
        body: {
          email: email.trim(),
          code: code.trim(),
          new_password: password,
        },
      })
      setDone(true)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <div className="auth-card">
        {done ? (
          <>
            <div className="auth-status">
              <div className="auth-status__icon">
                <Icon name="checkCircle" size={24} />
              </div>
              <h1 className="auth-status__title">Пароль обновлён</h1>
              <p className="auth-status__text">
                Теперь можно войти с новым паролем. Остальные активные сессии
                завершены.
              </p>
            </div>
            <div className="stack" style={{ marginTop: 22 }}>
              <Link className="btn btn--primary btn--block" to="/login">
                Войти
              </Link>
            </div>
          </>
        ) : (
          <>
            <div className="auth-card__head">
              <h1>Новый пароль</h1>
              <p className="auth-card__text">
                Введите код подтверждения из письма и придумайте новый пароль.
              </p>
            </div>

            {error ? (
              <div className="alert alert--error" role="alert" style={{ marginTop: 20 }}>
                <Icon name="alert" size={16} className="alert__icon" />
                <div className="alert__body">
                  <p className="alert__title">Не удалось обновить пароль</p>
                  <p className="alert__text">{error}</p>
                  <p className="alert__text">
                    <Link to="/forgot">Запросить новый код</Link>
                  </p>
                </div>
              </div>
            ) : null}

            <form className="auth-form" onSubmit={submit} noValidate>
              <Field label="Email" htmlFor="reset-email" error={errors.email}>
                <div className="field__control">
                  <Icon name="mail" size={16} className="input-icon" />
                  <input
                    id="reset-email"
                    className="input input--with-icon"
                    type="email"
                    value={email}
                    onChange={(event) => {
                      setEmail(event.target.value)
                      if (errors.email) setErrors((prev) => ({ ...prev, email: '' }))
                    }}
                    autoComplete="email"
                    placeholder="student@example.com"
                    data-testid="reset-email"
                  />
                </div>
              </Field>

              <Field
                label="Код из письма"
                htmlFor="reset-code"
                error={errors.code}
                hint="6 цифр, действует 10 минут"
              >
                <input
                  id="reset-code"
                  className="input reset-code-input"
                  type="text"
                  value={code}
                  onChange={(event) => {
                    // Оставляем только цифры: код всегда 6-значный.
                    const digits = event.target.value.replace(/\D/g, '').slice(0, 6)
                    setCode(digits)
                    if (errors.code) setErrors((prev) => ({ ...prev, code: '' }))
                  }}
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  placeholder="000000"
                  maxLength={6}
                  aria-invalid={errors.code ? 'true' : undefined}
                  data-testid="reset-code"
                />
              </Field>

              <Field
                label="Новый пароль"
                htmlFor="reset-password"
                error={errors.password}
                hint="Минимум 8 символов"
              >
                <PasswordInput
                  id="reset-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="new-password"
                  placeholder="Новый пароль"
                  data-testid="reset-password"
                />
              </Field>

              <Field
                label="Повторите пароль"
                htmlFor="reset-confirm"
                error={errors.confirm}
              >
                <PasswordInput
                  id="reset-confirm"
                  value={confirm}
                  onChange={(event) => setConfirm(event.target.value)}
                  autoComplete="new-password"
                  placeholder="Ещё раз"
                  data-testid="reset-confirm"
                />
              </Field>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                block
                loading={busy}
                className="auth-submit"
                data-testid="reset-submit"
              >
                Сохранить пароль
              </Button>
            </form>

            <div className="auth-footer">
              <Link to="/login">Вернуться ко входу</Link>
              <span className="subtle">·</span>
              <Link to="/forgot">Получить новый код</Link>
            </div>
          </>
        )}
      </div>
    </AuthLayout>
  )
}
