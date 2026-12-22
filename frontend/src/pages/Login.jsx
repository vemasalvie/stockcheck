import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import AuthFrame from '../components/AuthFrame'
import FieldError, { FormError } from '../components/FieldError'

export default function Login() {
  const { user, loading, login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  if (loading) return <div className="screen-status" role="status">Checking your session…</div>
  if (user) return <Navigate to="/dashboard" replace />

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError(null)
    try { await login(email.trim(), password) }
    catch (err) { setError(err) }
    finally { setBusy(false) }
  }

  return (
    <AuthFrame>
      <h2>Welcome back</h2>
      <p className="muted">Sign in to your StockCheck workspace.</p>
      <form className="form-stack" onSubmit={submit}>
        <label htmlFor="login-email">Email address</label>
        <input id="login-email" type="email" autoComplete="username" maxLength={100} value={email} onChange={e => setEmail(e.target.value)} required />
        <FieldError error={error} field="email" />
        <label htmlFor="login-password">Password</label>
        <input id="login-password" type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} required />
        <FieldError error={error} field="password" />
        <FormError error={error} fieldNames={['email', 'password']} />
        <button className="button button-primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
      <p className="auth-switch">New to StockCheck? <Link to="/register">Create an account</Link></p>
    </AuthFrame>
  )
}
