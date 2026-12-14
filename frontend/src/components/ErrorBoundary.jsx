import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch(error, info) {
    if (import.meta.env.DEV) {
      console.error('Unhandled UI error', error, info)
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="notfound">
          <div className="notfound__inner">
            <p className="eyebrow">Неожиданная ошибка</p>
            <h1>Что-то сломалось на этой странице</h1>
            <p className="muted">
              Данные не потеряны. Обновите страницу — если ошибка повторится,
              вернитесь на главную.
            </p>
            <div className="notfound__actions">
              <button
                type="button"
                className="btn btn--primary"
                onClick={() => window.location.reload()}
              >
                Обновить страницу
              </button>
              <a className="btn btn--secondary" href="/">
                На главную
              </a>
            </div>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
