import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { LogOut, UserRound } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from './FieldError'

const titles = { '/dashboard': 'Overview', '/profile': 'My profile', '/users': 'Users', '/products': 'Products', '/categories': 'Categories', '/suppliers': 'Suppliers', '/transactions': 'Transactions', '/simulator': 'What-if simulator' }

export default function Header() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function handleLogout() {
    setBusy(true)
    setError('')
    try { await logout() }
    catch (err) { setError(errorMessage(err) || 'Logout failed. Try again.') }
    finally { setBusy(false) }
  }

  return (
    <header className="topbar">
      <div><span className="breadcrumb">Workspace / {titles[pathname] || 'StockCheck'}</span></div>
      <div className="header-actions">
        <Link to="/profile" className="profile-link"><span className="avatar"><UserRound size={17} strokeWidth={1.6} /></span><span className="profile-name">{user.name}</span></Link>
        <button className="button button-small button-outline" onClick={handleLogout} disabled={busy}><LogOut size={16} />{busy ? 'Signing out…' : 'Logout'}</button>
      </div>
      {error && <div className="header-error" role="alert">{error}</div>}
    </header>
  )
}
