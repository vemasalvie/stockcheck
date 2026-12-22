import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { FormError } from '../components/FieldError'

export default function Users() {
  const { request } = useAuth()
  const [users, setUsers] = useState(null)
  const [error, setError] = useState(null)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    request('/admin/users')
      .then(result => { if (active) setUsers(result) })
      .catch(err => { if (active) setError(err) })
    return () => { active = false }
  }, [request, revision])

  return <>
    <div className="page-heading"><div><h1>Users</h1><p className="muted">Staff and administrator accounts.</p></div></div>
    <section className="panel">
      {error ? <><FormError error={error} /><button className="button button-outline" onClick={() => { setError(null); setRevision(v => v + 1) }}>Retry</button></> :
        !users ? <p role="status">Loading accounts…</p> :
          users.length === 0 ? <p className="muted">No accounts found.</p> :
            <table className="data-table"><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th></tr></thead><tbody>{users.map(user =>
              <tr key={user.id}><td>{user.name}</td><td>{user.email}</td><td>{user.role}</td><td>{user.is_active ? 'Active' : 'Blocked'}</td></tr>
            )}</tbody></table>}
    </section>
  </>
}
