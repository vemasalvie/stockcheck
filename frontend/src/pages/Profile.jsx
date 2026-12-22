import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import FieldError, { FormError } from '../components/FieldError'

export default function Profile() {
  const { user, updateName } = useAuth()
  const [name, setName] = useState(user.name)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState(false)

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    if (!name.trim()) { setError({ details: { name: ["Display name cannot be blank."] } }); setSaved(false); return }
    setError(null)
    setSaved(false)
    setBusy(true)
    try { const profile = await updateName(name.trim()); setName(profile.name); setSaved(true) }
    catch (err) { setError(err) }
    finally { setBusy(false) }
  }

  return <>
    <div className="page-heading"><div><h1>My profile</h1><p className="muted">Manage your display name.</p></div></div>
    <section className="panel form-panel">
      <form className="form-stack" onSubmit={submit}>
        <label htmlFor="profile-name">Display name</label>
        <input id="profile-name" value={name} onChange={e => { setName(e.target.value); setSaved(false); setError(null) }} maxLength={80} required />
        <FieldError error={error} field="name" />
        <label htmlFor="profile-email">Email</label>
        <input id="profile-email" type="email" value={user.email} readOnly />
        <label htmlFor="profile-role">Role</label>
        <input id="profile-role" value={user.role} readOnly />
        <FormError error={error} fieldNames={['name']} />
        {saved && <p role="status" className="success-box">Display name saved.</p>}
        <button className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button>
      </form>
    </section>
  </>
}
