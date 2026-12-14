import { Link } from 'react-router-dom'
import Logo from '../components/Logo.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function NotFoundPage() {
  const { isAuthenticated } = useAuth()

  return (
    <div className="notfound">
      <div className="notfound__inner">
        <Logo to={isAuthenticated ? '/' : '/login'} subtitle="" />
        <p className="notfound__code">404</p>
        <h1>Страница не найдена</h1>
        <p className="muted">
          Возможно, ссылка устарела. Вернитесь к задачам или войдите снова.
        </p>
        <div className="notfound__actions">
          <Link className="btn btn--primary" to={isAuthenticated ? '/' : '/login'}>
            {isAuthenticated ? 'К задачам' : 'Ко входу'}
          </Link>
          {isAuthenticated ? (
            <Link className="btn btn--secondary" to="/stats">
              Статистика
            </Link>
          ) : (
            <Link className="btn btn--secondary" to="/register">
              Создать аккаунт
            </Link>
          )}
        </div>
      </div>
    </div>
  )
}
