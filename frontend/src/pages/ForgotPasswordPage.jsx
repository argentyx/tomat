import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'

export default function ForgotPasswordPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [ttl, setTtl] = useState(10)
  const [error, setError] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [busy, setBusy] = useState(false)

  async function requestReset(event) {
    if (event) event.preventDefault()
    if (!email.trim()) {
      setFieldError('Введите email')
      return
    }
    setFieldError('')
    setError('')
    setBusy(true)
    try {
      const result = await api('/auth/forgot-password', {
        method: 'POST',
        body: { email: email.trim() },
      })
      setSent(true)
      setTtl(result.expires_in_minutes || 10)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  function goToCodeStep() {
    navigate(`/reset?email=${encodeURIComponent(email.trim())}`)
  }

  return (
    <AuthLayout>
      <div className="auth-card">
        {sent ? (
          <>
            <div className="auth-status">
              <div className="auth-status__icon">
                <Icon name="mail" size={24} />
              </div>
              <h1 className="auth-status__title">Проверьте почту</h1>
              <p className="auth-status__text">
                Если аккаунт с адресом <strong>{email}</strong> существует, мы
                отправили на него код подтверждения. Он действует {ttl} минут.
              </p>
            </div>

            {error ? (
              <div className="alert alert--error" role="alert" style={{ marginTop: 16 }}>
                <Icon name="alert" size={16} className="alert__icon" />
                <div className="alert__body">{error}</div>
              </div>
            ) : null}

            <div className="stack" style={{ marginTop: 22 }}>
              <Button variant="primary" block onClick={goToCodeStep}>
                Ввести код
              </Button>
              <Button
                variant="secondary"
                block
                onClick={() => requestReset()}
                loading={busy}
              >
                Отправить ещё раз
              </Button>
              <Button
                variant="ghost"
                block
                onClick={() => setSent(false)}
                disabled={busy}
              >
                Изменить email
              </Button>
            </div>

            <div className="auth-footer">
              <Link to="/login">Вернуться ко входу</Link>
            </div>
          </>
        ) : (
          <>
            <div className="auth-card__head">
              <h1>Восстановить пароль</h1>
              <p className="auth-card__text">
                Укажите email, который использовали при регистрации. Мы пришлём
                код подтверждения.
              </p>
            </div>

            {error ? (
              <div className="alert alert--error" role="alert" style={{ marginTop: 20 }}>
                <Icon name="alert" size={16} className="alert__icon" />
                <div className="alert__body">
                  <p className="alert__title">Не удалось отправить код</p>
                  <p className="alert__text">{error}</p>
                </div>
              </div>
            ) : null}

            <form className="auth-form" onSubmit={requestReset} noValidate>
              <Field label="Email" htmlFor="forgot-email" error={fieldError}>
                <div className="field__control">
                  <Icon name="mail" size={16} className="input-icon" />
                  <input
                    id="forgot-email"
                    className="input input--with-icon"
                    type="email"
                    value={email}
                    onChange={(event) => {
                      setEmail(event.target.value)
                      if (fieldError) setFieldError('')
                    }}
                    autoComplete="email"
                    placeholder="student@example.com"
                    aria-invalid={fieldError ? 'true' : undefined}
                    data-testid="forgot-email"
                  />
                </div>
              </Field>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                block
                loading={busy}
                className="auth-submit"
                data-testid="forgot-submit"
              >
                Получить код
              </Button>
            </form>

            <div className="auth-footer">
              <Link to="/login">Вернуться ко входу</Link>
            </div>
          </>
        )}
      </div>
    </AuthLayout>
  )
}
