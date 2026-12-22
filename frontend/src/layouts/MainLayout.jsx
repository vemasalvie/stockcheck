import { Outlet } from 'react-router-dom'
import Header from '../components/Header'
import Sidebar from '../components/Sidebar'

export default function MainLayout() {
  return <div className="app-shell"><Sidebar /><div className="main-shell"><Header /><main className="main-content"><Outlet /></main></div></div>
}
