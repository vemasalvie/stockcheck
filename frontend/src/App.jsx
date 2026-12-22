import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import MainLayout from './layouts/MainLayout'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Catalog from './pages/Catalog'
import Transactions from './pages/Transactions'
import Simulator from './pages/Simulator'
import Profile from './pages/Profile'
import Users from './pages/Users'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<MainLayout />}>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/products" element={<Catalog key="products" resource="products" />} />
              <Route path="/categories" element={<Catalog key="categories" resource="categories" />} />
              <Route path="/suppliers" element={<Catalog key="suppliers" resource="suppliers" />} />
              <Route path="/transactions" element={<Transactions />} />
              <Route path="/simulator" element={<Simulator />} />
              <Route path="/profile" element={<Profile />} />
              <Route element={<ProtectedRoute adminOnly />}>
                <Route path="/users" element={<Users />} />
              </Route>
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
