import Logo from './Logo.jsx'
import Icon from './Icon.jsx'

export default function BootScreen({ error, onRetry, onLogout }) {
  return (
    <div className="boot" role="status" aria-live="polite">
      <div className="boot__inner">
        <Logo to="/" subtitle="" />
        {error ? (
          <>
            <p style={{ maxWidth: 340, textAlign: 'center' }}>{error}</p>
            <div style={{ display: 'flex', gap: 8 }}>
              {onRetry ? (
                <button type="button" className="btn btn--secondary btn--sm" onClick={onRetry}>
                  <Icon name="refresh" size={14} />
                  Повторить
                </button>
              ) : null}
              {onLogout ? (
                <button type="button" className="btn btn--ghost btn--sm" onClick={onLogout}>
                  Выйти
                </button>
              ) : null}
            </div>
          </>
        ) : (
          <>
            <span className="spinner" aria-label="Загрузка" />
            <span>Загружаем рабочее пространство…</span>
          </>
        )}
      </div>
    </div>
  )
}
