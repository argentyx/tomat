import { useState } from 'react'
import Icon from './Icon.jsx'

export default function Field({
  label,
  htmlFor,
  hint,
  error,
  optional = false,
  children,
  className = '',
}) {
  return (
    <div className={`field ${className}`.trim()}>
      {label ? (
        <label className="field__label" htmlFor={htmlFor}>
          <span>{label}</span>
          {optional ? <span className="field__optional">необязательно</span> : null}
        </label>
      ) : null}
      {children}
      {error ? (
        <p className="field__error" role="alert">
          <Icon name="alert" size={13} />
          <span>{error}</span>
        </p>
      ) : hint ? (
        <p className="field__hint">{hint}</p>
      ) : null}
    </div>
  )
}

export function PasswordInput({
  id,
  value,
  onChange,
  autoComplete,
  placeholder,
  name,
  ...props
}) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="field__control">
      <Icon name="lock" size={16} className="input-icon" />
      <input
        id={id}
        name={name}
        type={visible ? 'text' : 'password'}
        className="input input--with-icon input--with-action"
        value={value}
        onChange={onChange}
        autoComplete={autoComplete}
        placeholder={placeholder}
        {...props}
      />
      <button
        type="button"
        className="input-action"
        onClick={() => setVisible((current) => !current)}
        aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'}
        aria-pressed={visible}
      >
        <Icon name={visible ? 'eyeOff' : 'eye'} size={16} />
      </button>
    </div>
  )
}
