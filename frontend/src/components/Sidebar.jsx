import { LayoutDashboard, UserRound, UsersRound, Package, Tags, Truck, ArrowLeftRight, Calculator } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import Brand from './Brand'

export default function Sidebar() {
  const { user } = useAuth()
  const nav = [
    { to: '/dashboard', label: 'Dashboard', Icon: LayoutDashboard },
    { to: '/products', label: 'Products', Icon: Package },
    { to: '/categories', label: 'Categories', Icon: Tags },
    { to: '/suppliers', label: 'Suppliers', Icon: Truck },
    { to: '/transactions', label: 'Transactions', Icon: ArrowLeftRight },
    { to: '/simulator', label: 'What-if simulator', Icon: Calculator },
    { to: '/profile', label: 'My profile', Icon: UserRound },
    ...(user.role === 'ADMIN' ? [{ to: '/users', label: 'Users', Icon: UsersRound }] : []),
  ]
  return (
    <aside className="sidebar">
      <Brand />
      <nav className="main-nav" aria-label="Main navigation">
        {nav.map(({ to, label, Icon }) => (
          <NavLink key={to} to={to} className={({ isActive }) => 'nav-item' + (isActive ? ' active' : '')}>
            <Icon size={19} strokeWidth={1.6} /><span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-footer"><span className="role-pill">{user.role === 'ADMIN' ? 'Administrator' : 'Shop staff'}</span></div>
    </aside>
  )
}
