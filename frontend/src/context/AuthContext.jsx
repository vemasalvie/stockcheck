import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { apiRequest } from '../services/api'

const AuthContext = createContext(null)
const SESSION_KEY = 'stockcheck.session'

function readSession() {
  try {
    const value = JSON.parse(sessionStorage.getItem(SESSION_KEY) || 'null')
    return value?.token && value.expiresAt > Date.now() ? value : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession)
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(session))

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(SESSION_KEY)
    setSession(null)
    setUser(null)
    setLoading(false)
  }, [])

  // Revalidate the stored token and live role when the app reloads.
  useEffect(() => {
    if (!session) return
    let active = true
    const timeout = window.setTimeout(clearSession, Math.max(0, session.expiresAt - Date.now()))
    apiRequest('/auth/me', { token: session.token })
      .then(profile => { if (active) setUser(profile) })
      .catch(() => { if (active) clearSession() })
      .finally(() => { if (active) setLoading(false) })
    return () => {
      active = false
      window.clearTimeout(timeout)
    }
  }, [session, clearSession])

  const login = useCallback(async (email, password) => {
    const result = await apiRequest('/auth/login', {
      method: 'POST', body: { email, password },
    })
    const next = {
      token: result.token,
      expiresAt: Date.now() + result.expires_in * 1000,
    }
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(next))
    setUser(result.user)
    setSession(next)
  }, [])

  const register = useCallback((name, email, password) => apiRequest('/auth/register', {
    method: 'POST', body: { name, email, password },
  }), [])

  const request = useCallback(async (path, options = {}) => {
    if (!session?.token) throw new Error('Please sign in again.')
    try {
      return await apiRequest(path, { ...options, token: session.token })
    } catch (error) {
      if (error.status === 401) clearSession()
      throw error
    }
  }, [session, clearSession])

  const logout = useCallback(async () => {
    // Django invalidates all previously issued tokens on successful logout.
    try {
      await request('/auth/logout', { method: 'POST' })
      clearSession()
    } catch (error) {
      if (error.status !== 401) throw error
    }
  }, [request, clearSession])

  const updateName = useCallback(async name => {
    const profile = await request('/auth/me', { method: 'PATCH', body: { name } })
    setUser(profile)
    return profile
  }, [request])

  const value = useMemo(() => ({
    user, loading, login, register, logout, request, updateName,
  }), [user, loading, login, register, logout, request, updateName])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be inside AuthProvider')
  return context
}
