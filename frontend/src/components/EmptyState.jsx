import Icon from './Icon.jsx'

export function EmptyState({ icon = 'sparkles', title, text, children }) {
  return (
    <div className="empty">
      <div className="empty__art">
        <Icon name={icon} size={26} strokeWidth={1.5} />
      </div>
      <p className="empty__title">{title}</p>
      {text ? <p className="empty__text">{text}</p> : null}
      {children ? <div className="empty__actions">{children}</div> : null}
    </div>
  )
}

export function ErrorState({ title = 'Что-то пошло не так', text, onRetry }) {
  return (
    <div className="empty" role="alert">
      <div className="empty__art">
        <Icon name="alert" size={26} strokeWidth={1.5} />
      </div>
      <p className="empty__title">{title}</p>
      {text ? <p className="empty__text">{text}</p> : null}
      {onRetry ? (
        <div className="empty__actions">
          <button type="button" className="btn btn--secondary btn--sm" onClick={onRetry}>
            <Icon name="refresh" size={14} />
            Повторить
          </button>
        </div>
      ) : null}
    </div>
  )
}
