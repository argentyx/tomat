import { useEffect, useRef, useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import Icon from './Icon.jsx'
import Logo from './Logo.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { firstName, initials } from '../lib/format.js'

function UserMenu() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    function onPointerDown(event) {
      if (!wrapRef.current?.contains(event.target)) setOpen(false)
    }
    function onKeyDown(event) {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  function signOut() {
    setOpen(false)
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="menu" ref={wrapRef}>
      <button
        type="button"
        className="user-button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Меню аккаунта"
        onClick={() => setOpen((current) => !current)}
      >
        <span className="avatar">{initials(user?.display_name)}</span>
        <span className="user-button__name">{firstName(user?.display_name)}</span>
        <Icon name="chevronDown" size={14} />
      </button>

      {open ? (
        <div className="menu__panel" role="menu">
          <div className="menu__head">
            <p className="menu__name">{user?.display_name}</p>
            <p className="menu__email">{user?.email}</p>
          </div>
          <NavLink
            to="/settings"
            className="menu__item"
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            <Icon name="settings" size={16} />
            Настройки
          </NavLink>
          <NavLink
            to="/stats"
            className="menu__item"
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            <Icon name="chart" size={16} />
            Статистика
          </NavLink>
          <div className="menu__sep" />
          <button
            type="button"
            className="menu__item menu__item--danger"
            role="menuitem"
            onClick={signOut}
          >
            <Icon name="logout" size={16} />
            Выйти
          </button>
        </div>
      ) : null}
    </div>
  )
}

export default function AppHeader() {
  return (
    <header className="app-header">
      <div className="container app-header__inner">
        <Logo />
        <nav className="app-nav" aria-label="Основная навигация">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `app-nav__link ${isActive ? 'is-active' : ''}`.trim()
            }
          >
            <Icon name="grid" size={15} />
            Обзор
          </NavLink>
          <NavLink
            to="/stats"
            className={({ isActive }) =>
              `app-nav__link ${isActive ? 'is-active' : ''}`.trim()
            }
          >
            <Icon name="chart" size={15} />
            Статистика
          </NavLink>
        </nav>
        <div className="header-actions">
          <UserMenu />
        </div>
      </div>
    </header>
  )
}
