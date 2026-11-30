import Logo from './Logo.jsx'

export default function AuthLayout({ children }) {
  return (
    <div className="auth-layout">
      <aside className="auth-aside">
        <Logo to="/login" subtitle="Рабочее пространство" />
        <p className="auth-aside__mobile-note">Задачи · Таймер · Статистика</p>
        <div className="auth-aside__main">
          <p className="auth-aside__eyebrow">Тише. Глубже. Дальше.</p>
          <h2>Место для работы, которая важна.</h2>
          <p className="auth-aside__text">
            Один список задач, честный таймер и статистика, которая помогает
            держать ритм. Без лишнего шума.
          </p>
          <ul className="auth-points">
            <li className="auth-point">
              <span className="auth-point__num">01</span>
              <span>25 минут фокуса и короткий отдых без ручного счёта</span>
            </li>
            <li className="auth-point">
              <span className="auth-point__num">02</span>
              <span>Задачи с дедлайнами и спокойная работа с одним делом</span>
            </li>
            <li className="auth-point">
              <span className="auth-point__num">03</span>
              <span>История сессий, серия активных дней и нагрузка по задачам</span>
            </li>
          </ul>
        </div>
        <p className="auth-aside__foot">
          Данные хранятся в PostgreSQL. Пароли — только в виде bcrypt-хешей,
          доступ к задачам — только у владельца аккаунта.
        </p>
      </aside>
      <main className="auth-main">{children}</main>
    </div>
  )
}
