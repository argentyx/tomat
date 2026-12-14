import { Outlet } from 'react-router-dom'
import AppHeader from './AppHeader.jsx'
import MobileNav from './MobileNav.jsx'

export default function AppLayout() {
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        К содержимому
      </a>
      <AppHeader />
      <main className="app-main page" id="main-content">
        <div className="container">
          <Outlet />
        </div>
      </main>
      <MobileNav />
    </div>
  )
}
