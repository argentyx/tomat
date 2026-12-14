import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import Icon from '../components/Icon.jsx'

const ToastContext = createContext(null)

const toneIcon = {
  success: 'checkCircle',
  error: 'alert',
  info: 'info',
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const timers = useRef(new Map())
  const counter = useRef(0)

  const dismiss = useCallback((id) => {
    const timer = timers.current.get(id)
    if (timer) {
      clearTimeout(timer)
      timers.current.delete(id)
    }
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const push = useCallback(
    ({ title, text, tone = 'info', duration }) => {
      counter.current += 1
      const id = counter.current
      const item = { id, title, text, tone }
      setToasts((current) => {
        // Replace an identical toast instead of stacking duplicates during
        // rapid actions (e.g. adding several tasks in a row).
        const withoutDuplicate = current.filter(
          (toastItem) =>
            !(toastItem.title === title && toastItem.text === text)
        )
        return [...withoutDuplicate.slice(-2), item]
      })
      const ms = duration ?? (tone === 'error' ? 7000 : 4500)
      const timer = setTimeout(() => dismiss(id), ms)
      timers.current.set(id, timer)
      return id
    },
    [dismiss]
  )

  useEffect(() => {
    const map = timers.current
    return () => {
      map.forEach(clearTimeout)
      map.clear()
    }
  }, [])

  const value = useMemo(() => ({ push, dismiss }), [push, dismiss])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-region" aria-live="polite" aria-atomic="false">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`toast toast--${toast.tone}`}
            role={toast.tone === 'error' ? 'alert' : 'status'}
          >
            <Icon
              name={toneIcon[toast.tone] || 'info'}
              size={18}
              className="toast__icon"
            />
            <div className="toast__body">
              <p className="toast__title">{toast.title}</p>
              {toast.text ? <p className="toast__text">{toast.text}</p> : null}
            </div>
            <button
              type="button"
              className="toast__close"
              onClick={() => dismiss(toast.id)}
              aria-label="Закрыть уведомление"
            >
              <Icon name="x" size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const context = useContext(ToastContext)
  if (!context) throw new Error('useToast must be used within ToastProvider')
  return context
}
