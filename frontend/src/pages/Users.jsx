import { useEffect, useState } from 'react'
import { Pencil, RefreshCw } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import FieldError, { FormError } from '../components/FieldError'
import '../styles/operations.css'

export default function Users() {
  const { user, request } = useAuth()
  const [users, setUsers] = useState(null)
  const [error, setError] = useState(null)
  const [revision, setRevision] = useState(0)
  const [editing, setEditing] = useState(null)
  const [role, setRole] = useState('USER')
  const [active, setActive] = useState(true)
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState(null)
  const [notice, setNotice] = useState('')
  useEffect(() => {
    let live = true
    setUsers(null); setError(null)
    request('/admin/users').then(items => { if (live) setUsers(items) }).catch(err => { if (live) setError(err) })
    return () => { live = false }
  }, [request, revision])
  function edit(account) {
    setEditing(account); setRole(account.role); setActive(account.is_active); setFormError(null); setNotice('')
  }
  async function save(event) {
    event.preventDefault()
    if (busy || !editing) return
    const body = {}
    if (role !== editing.role) body.role = role
    if (active !== editing.is_active) body.is_active = active
    if (!Object.keys(body).length) { setEditing(null); return }
    if (!window.confirm('Apply these account permission changes?'+(editing.id === user.id ? ' Your session may end.' : ''))) return
    setBusy(true); setFormError(null)
    try {
      await request('/admin/users/' + editing.id, { method: 'PATCH', body })
      setEditing(null); setNotice('Account updated.'); setRevision(n => n + 1)
      // The backend invalidates previous JWTs when role/status changes.
      if (editing.id === user.id) {
        try { await request('/auth/me') } catch { /* AuthContext handles 401 and signs out. */ }
      }
    } catch (err) { setFormError(err) }
    finally { setBusy(false) }
  }
  return <div className="ops-page">
    <div className="page-heading"><div><h1>Users</h1><p className="muted">Manage staff and administrator access.</p></div><button className="button button-outline" disabled={busy} onClick={() => setRevision(n => n + 1)}><RefreshCw size={16}/>Refresh</button></div>
    {notice && <p className="success-box" role="status">{notice}</p>}
    {editing && <section className="panel ops-panel"><h2>Edit account — {editing.name}</h2><p className="muted small">{editing.email}</p><form className="ops-form" onSubmit={save}><div className="ops-fields">
      <div><label htmlFor="edit-role">Role</label><select id="edit-role" disabled={busy} value={role} onChange={e => setRole(e.target.value)}><option value="USER">Shop staff</option><option value="ADMIN">Administrator</option></select><FieldError error={formError} field="role"/></div>
      <div><label className="ops-check"><input type="checkbox" checked={active} disabled={busy} onChange={e => setActive(e.target.checked)}/>Active account</label><FieldError error={formError} field="is_active"/></div>
    </div><FormError error={formError} fieldNames={['role','is_active']}/><div className="ops-actions"><button className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button><button type="button" className="button button-outline" disabled={busy} onClick={() => setEditing(null)}>Cancel</button></div></form></section>}
    <section className="panel ops-panel">{error ? <FormError error={error}/> : !users ? <p role="status">Loading accounts…</p> : !users.length ? <p className="muted">No accounts found.</p> : <div className="ops-table-scroll"><table className="data-table ops-table"><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.map(account => <tr key={account.id}><td>{account.name}</td><td>{account.email}</td><td>{account.role}</td><td><span className={'ops-tag '+(account.is_active ? 'restock' : 'sale')}>{account.is_active ? 'Active' : 'Blocked'}</span></td><td><button type="button" className="button button-outline button-small" disabled={busy} aria-label={'Edit '+account.name} onClick={() => edit(account)}><Pencil size={15}/>Edit</button></td></tr>)}</tbody></table></div>}</section>
  </div>
}
