import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import AuthFrame from '../components/AuthFrame'
import FieldError, { FormError } from '../components/FieldError'

export default function Register() {
  const { user, loading, register } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState('')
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
    try {
      await register(name.trim(), email.trim(), password)
      navigate('/login', { replace: true })
    } catch (err) { setError(err) }
    finally { setBusy(false) }
  }

  return (
    <AuthFrame>
      <h2>Create your account</h2>
      <p className="muted">New accounts are created with shop staff access.</p>
      <form className="form-stack" onSubmit={submit}>
        <label htmlFor="register-name">Display name</label>
        <input id="register-name" autoComplete="name" value={name} onChange={e => setName(e.target.value)} maxLength={80} required />
        <FieldError error={error} field="name" />
        <label htmlFor="register-email">Email address</label>
        <input id="register-email" type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} maxLength={100} required />
        <FieldError error={error} field="email" />
        <label htmlFor="register-password">Password</label>
        <input id="register-password" type="password" autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)} minLength={8} required />
        <span className="muted small">At least 8 characters.</span>
        <FieldError error={error} field="password" />
        <FormError error={error} fieldNames={['name', 'email', 'password']} />
        <button className="button button-primary" disabled={busy}>{busy ? 'Creating account…' : 'Create account'}</button>
      </form>
      <p className="auth-switch">Already have an account? <Link to="/login">Sign in</Link></p>
    </AuthFrame>
  )
}
