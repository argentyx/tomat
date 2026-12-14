import { Link } from 'react-router-dom'

export function LogoMark() {
  return (
    <span className="brand__mark" aria-hidden="true">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.7" />
        <circle cx="12" cy="12" r="3" fill="currentColor" />
      </svg>
    </span>
  )
}

export default function Logo({ to = '/', subtitle = 'Рабочее пространство' }) {
  return (
    <Link className="brand" to={to} aria-label="Фокус — на главную">
      <LogoMark />
      <span className="brand__text">
        <span className="brand__name">
          фокус<span>.</span>
        </span>
        {subtitle ? <span className="brand__sub">{subtitle}</span> : null}
      </span>
    </Link>
  )
}
