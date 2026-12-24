import { useEffect, useState } from 'react'
import { Plus, Search, RefreshCw, Eye, Pencil, Trash2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import FieldError, { FormError } from '../components/FieldError'
import '../styles/catalog.css'
import PaginatedList from '../components/PaginatedList'

const CONFIG = {
  products: { title: 'Products', singular: 'product', fields: [
    { key: 'name', label: 'Product name', max: 100 },
    { key: 'category_id', label: 'Category', kind: 'category' },
    { key: 'supplier_id', label: 'Supplier', kind: 'supplier' },
    { key: 'unit_cost_fen', label: 'Unit cost (CNY)', kind: 'money' },
    { key: 'current_stock', label: 'Initial stock', kind: 'integer', min: 0, createOnly: true },
    { key: 'buffer_days', label: 'Buffer days', kind: 'integer', min: 0 },
    { key: 'active', label: 'Active product', kind: 'boolean' },
  ] },
  categories: { title: 'Categories', singular: 'category', fields: [{ key: 'name', label: 'Category name', max: 80 }] },
  suppliers: { title: 'Suppliers', singular: 'supplier', fields: [
    { key: 'name', label: 'Supplier name', max: 100 },
    { key: 'contact', label: 'Contact', max: 120, optional: true },
    { key: 'lead_time', label: 'Lead time (days)', kind: 'integer', min: 1 },
  ] },
}
const INT_MAX = 2147483647
const money = fen => new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY' }).format(fen / 100)

function initialDraft(fields, record) {
  return Object.fromEntries(fields.map(field => {
    const value = record?.[field.key]
    if (field.kind === 'boolean') return [field.key, value ?? true]
    if (field.kind === 'money') return [field.key, value == null ? '' : (value / 100).toFixed(2)]
    if (field.kind === 'integer') return [field.key, value == null ? String(field.min ?? 0) : String(value)]
    return [field.key, value == null ? '' : String(value)]
  }))
}

function parseBody(fields, draft, editing, record) {
  const body = {}
  const details = {}
  for (const field of fields) {
    if (editing && field.createOnly) continue
    let value = draft[field.key]
    if (field.kind === 'money') {
      if (!/^\d+(?:\.\d{1,2})?$/.test(value)) { details[field.key] = ['Enter a nonnegative amount with at most two decimal places.']; continue }
      const [whole, fraction = ''] = value.split('.')
      value = Number(whole) * 100 + Number(fraction.padEnd(2, '0'))
      if (!Number.isInteger(value) || value > INT_MAX) { details[field.key] = ['Amount exceeds the permitted range.']; continue }
    } else if (field.kind === 'integer' || field.kind === 'category' || field.kind === 'supplier') {
      const min = field.min ?? 1
      if (String(value).trim() === '' || !Number.isInteger(Number(value)) || Number(value) < min || Number(value) > INT_MAX) {
        details[field.key] = [`Enter a whole number between ${min} and ${INT_MAX}.`]; continue
      }
      value = Number(value)
    } else if (field.kind !== 'boolean') {
      value = value.trim()
      if ((!field.optional && !value) || value.length > (field.max ?? 100)) { details[field.key] = [`Enter a valid ${field.label.toLowerCase()}.`]; continue }
    }
    // PATCH only changed, permitted fields. Stock can only change through transactions.
    if (!editing || value !== record[field.key]) body[field.key] = value
  }
  if (Object.keys(details).length) {
    const error = new Error('Please check the form fields.')
    error.details = details
    throw error
  }
  return body
}

function CatalogField({ field, value, setValue, error, categories, suppliers, disabled }) {
  const id = 'catalog-' + field.key
  let control
  if (field.kind === 'boolean') {
    control = <label className="catalog-check" htmlFor={id}><input id={id} type="checkbox" checked={value} onChange={event => setValue(event.target.checked)} disabled={disabled} />{field.label}</label>
  } else if (field.kind === 'category' || field.kind === 'supplier') {
    const options = field.kind === 'category' ? categories : suppliers
    control = <><label htmlFor={id}>{field.label}</label><select id={id} value={value} required onChange={event => setValue(event.target.value)} disabled={disabled}><option value="">Select {field.label.toLowerCase()}</option>{options.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></>
  } else {
    control = <><label htmlFor={id}>{field.label}</label><input id={id} type={field.kind === 'integer' || field.kind === 'money' ? 'number' : 'text'} min={field.kind === 'money' ? 0 : field.min} max={field.kind === 'money' ? INT_MAX / 100 : field.kind === 'integer' ? INT_MAX : undefined} step={field.kind === 'money' ? '0.01' : field.kind === 'integer' ? '1' : undefined} maxLength={field.max} value={value} onChange={event => setValue(event.target.value)} required={!field.optional} disabled={disabled} /></>
  }
  return <div className="catalog-field">{control}<FieldError error={error} field={field.key} /></div>
}

const emptyFilters = { search: '', category_id: '', active: '' }

export default function Catalog({ resource }) {
  const { user, request } = useAuth()
  const admin = user.role === 'ADMIN'
  const config = CONFIG[resource]
  const isProduct = resource === 'products'
  const endpoint = '/' + resource
  const [rows, setRows] = useState([])
  const [categories, setCategories] = useState([])
  const [suppliers, setSuppliers] = useState([])
  const [filters, setFilters] = useState(emptyFilters)
  const [applied, setApplied] = useState(emptyFilters)
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState(null)
  const [revision, setRevision] = useState(0)
  const [mode, setMode] = useState(null)
  const [record, setRecord] = useState(null)
  const [draft, setDraft] = useState({})
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState(null)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let active = true
    const params = new URLSearchParams(Object.entries(applied).filter(([, val]) => val !== ''))
    const path = endpoint + (isProduct && params.size ? '?' + params : '')
    const calls = isProduct
      ? [request(path), request('/categories'), request('/suppliers')]
      : [request(path)]
    Promise.all(calls)
      .then(([items, cats = [], sups = []]) => { if (active) { setRows(items); setCategories(cats); setSuppliers(sups) } })
      .catch(error => { if (active) setListError(error) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [request, endpoint, isProduct, applied, revision])

  function reload() { setListError(null); setLoading(true); setRevision(v => v + 1) }
  function search(event) { event.preventDefault(); setListError(null); setLoading(true); setApplied({ ...filters, search: filters.search.trim() }) }
  function reset() { setListError(null); setLoading(true); setFilters({ ...emptyFilters }); setApplied({ ...emptyFilters }) }
  function close() { setMode(null); setFormError(null); setRecord(null) }

  function create() {
    setNotice(''); setFormError(null); setRecord(null)
    setDraft(initialDraft(config.fields)); setMode('new')
  }

  async function openRecord(id, nextMode) {
    setNotice(''); setFormError(null); setMode('loading'); setBusy(true)
    try {
      const result = await request(endpoint + '/' + id)
      setRecord(result); setDraft(initialDraft(config.fields, result)); setMode(nextMode)
    } catch (error) { setFormError(error); setMode('failed') }
    finally { setBusy(false) }
  }

  async function save(event) {
    event.preventDefault()
    if (busy || !admin) return
    setBusy(true); setFormError(null); setNotice('')
    try {
      const editing = mode === 'edit'
      const body = parseBody(config.fields, draft, editing, record)
      if (editing && Object.keys(body).length === 0) { setNotice('No changes to save.'); close(); return }
      await request(endpoint + (editing ? '/' + record.id : ''), { method: editing ? 'PATCH' : 'POST', body })
      setNotice(editing ? 'Changes saved.' : 'Record created.')
      close()
      reload()
    } catch (error) { setFormError(error) }
    finally { setBusy(false) }
  }

  async function remove(item) {
    if (!admin || busy) return
    const warning = isProduct ? 'Products with transaction history will be deactivated instead of deleted.' : 'Referenced records cannot be deleted.'
    if (!window.confirm(`Delete "${item.name}"? ${warning}`)) return
    setBusy(true); setNotice(''); setFormError(null); setRecord(item); setMode('loading')
    try {
      const result = await request(endpoint + '/' + item.id, { method: 'DELETE' })
      setNotice(result?.active === false ? 'Product deactivated. Transaction history is preserved.' : 'Record deleted.')
      close(); reload()
    } catch (error) { setFormError(error); setMode('failed') }
    finally { setBusy(false) }
  }

  const categoryName = id => categories.find(row => row.id === id)?.name ?? String(id)
  const supplierName = id => suppliers.find(row => row.id === id)?.name ?? String(id)
  const formatValue = (field, value) => {
    if (field.kind === 'category') return categoryName(value)
    if (field.kind === 'supplier') return supplierName(value)
    if (field.kind === 'money') return money(value)
    if (field.kind === 'boolean') return value ? 'Active' : 'Inactive'
    return value ?? '—'
  }

  return <div className="catalog-page">
    <div className="page-heading"><div><h1>{config.title}</h1><p className="muted">{admin ? `Manage your shop's ${config.title.toLowerCase()}.` : `View your shop's ${config.title.toLowerCase()}.`}</p></div><div className="catalog-actions"><button type="button" className="button button-outline" onClick={reload} disabled={loading || busy}><RefreshCw size={15} />Refresh</button>{admin && <button type="button" className="button button-primary" onClick={create} disabled={busy}><Plus size={16} />Add {config.singular}</button>}</div></div>
    {notice && <p className="success-box" role="status">{notice}</p>}
    {mode && <section className="panel catalog-editor" aria-label="Record details">
      <div className="catalog-panel-heading"><h2>{mode === 'new' ? `Add ${config.singular}` : mode === 'edit' ? `Edit ${config.singular}` : `${config.singular[0].toUpperCase() + config.singular.slice(1)} details`}</h2><button className="button button-outline button-small" onClick={close} disabled={busy}>Close</button></div>
      {mode === 'loading' ? <p role="status">Loading…</p> : mode === 'failed' ? <FormError error={formError} /> :
        mode === 'view' && record ? <><dl className="catalog-detail-grid">{config.fields.map(field => <div key={field.key}><dt>{field.key === 'current_stock' ? 'Current stock' : field.label}</dt><dd>{formatValue(field, record[field.key])}</dd></div>)}</dl>{admin && <button className="button button-outline" onClick={() => { setDraft(initialDraft(config.fields, record)); setMode('edit') }}><Pencil size={15} />Edit</button>}</> :
          <form onSubmit={save} className="catalog-edit-form">
            <div className="catalog-fields">{config.fields.filter(field => !(mode === 'edit' && field.createOnly)).map(field => <CatalogField key={field.key} field={field} value={draft[field.key]} setValue={value => setDraft(old => ({ ...old, [field.key]: value }))} error={formError} categories={categories} suppliers={suppliers} disabled={busy} />)}</div>
            {mode === 'edit' && isProduct && <p className="muted small">Current stock is changed through sale and restock transactions, not through product editing.</p>}
            <FormError error={formError} />
            <div className="catalog-actions"><button type="submit" className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save'}</button><button type="button" className="button button-outline" onClick={close} disabled={busy}>Cancel</button></div>
          </form>}
    </section>}
    <section className="panel catalog-panel">
      {isProduct && <form className="catalog-filters" onSubmit={search}>
        <div><label htmlFor="search-products">Search name</label><input id="search-products" value={filters.search} onChange={e => setFilters(old => ({ ...old, search: e.target.value }))} placeholder="Product name" /></div>
        <div><label htmlFor="filter-category">Category</label><select id="filter-category" value={filters.category_id} onChange={e => setFilters(old => ({ ...old, category_id: e.target.value }))}><option value="">All categories</option>{categories.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></div>
        <div><label htmlFor="filter-active">Status</label><select id="filter-active" value={filters.active} onChange={e => setFilters(old => ({ ...old, active: e.target.value }))}><option value="">All statuses</option><option value="true">Active</option><option value="false">Inactive</option></select></div>
        <div className="catalog-actions"><button className="button button-primary" type="submit" disabled={loading || busy}><Search size={15} />Search</button><button className="button button-outline" type="button" onClick={reset} disabled={loading || busy}>Clear</button></div>
      </form>}
      {loading ? <div className="catalog-empty" role="status">Loading {config.title.toLowerCase()}…</div> : listError ? <><FormError error={listError} /><button className="button button-outline" onClick={reload}>Retry</button></> : rows.length === 0 ? <p className="catalog-empty">No {config.title.toLowerCase()} found.</p> :
        <PaginatedList items={rows} label={config.title}>{pageRows => <table className="catalog-table">
          <thead><tr><th>Name</th>{isProduct && <><th>Category</th><th>Supplier</th><th>Unit cost</th><th>Stock</th><th>Status</th></>}{resource === 'suppliers' && <><th>Contact</th><th>Lead days</th></>}<th>Actions</th></tr></thead>
          <tbody>{pageRows.map(item => <tr key={item.id}><td data-label="Name">{item.name}</td>{isProduct && <><td data-label="Category">{categoryName(item.category_id)}</td><td data-label="Supplier">{supplierName(item.supplier_id)}</td><td data-label="Unit cost">{money(item.unit_cost_fen)}</td><td data-label="Stock">{item.current_stock}</td><td data-label="Status"><span className={item.active ? 'catalog-active' : 'catalog-inactive'}>{item.active ? 'Active' : 'Inactive'}</span></td></>}{resource === 'suppliers' && <><td data-label="Contact">{item.contact || '—'}</td><td data-label="Lead days">{item.lead_time}</td></>}
            <td data-label="Actions" className="catalog-row-actions"><button type="button" title="View" aria-label={`View ${item.name}`} className="catalog-icon" disabled={busy} onClick={() => openRecord(item.id, 'view')}><Eye size={17} strokeWidth={1.6} /></button>{admin && <><button type="button" title="Edit" aria-label={`Edit ${item.name}`} className="catalog-icon" disabled={busy} onClick={() => openRecord(item.id, 'edit')}><Pencil size={17} strokeWidth={1.6} /></button><button type="button" title="Delete" aria-label={`Delete ${item.name}`} className="catalog-icon catalog-delete" disabled={busy} onClick={() => remove(item)}><Trash2 size={17} strokeWidth={1.6} /></button></>}</td>
          </tr>)}</tbody>
        </table>}</PaginatedList>}
    </section>
  </div>
}
