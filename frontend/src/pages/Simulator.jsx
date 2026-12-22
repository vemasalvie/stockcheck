import { useEffect, useState } from 'react'
import { Calculator, Info, RefreshCw } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import FieldError, { FormError } from '../components/FieldError'
import { STATUS_LABELS } from '../components/dashboard/Charts'
import '../styles/operations.css'

const fields = [
  { key: 'demand_change_percent', label: 'Demand change (%)', min: -100, max: 1000, initial: '0', step: 'any' },
  { key: 'lead_time', label: 'Supplier lead time (days)', min: 1, max: 365, initial: '', step: '1' },
  { key: 'current_stock', label: 'Available stock (units)', min: 0, max: 2147483647, initial: '', step: '1' },
  { key: 'buffer_days', label: 'Safety buffer (days)', min: 0, max: 365, initial: '', step: '1' },
]
const defaults = () => Object.fromEntries(fields.map(f => [f.key, f.initial]))
const metrics = [
  ['daily_demand', 'Daily demand', ' units/day'], ['days_remaining', 'Days remaining', ' days'],
  ['lead_time_demand', 'Lead time demand', ' units'], ['safety_stock', 'Safety stock', ' units'],
  ['reorder_point', 'Reorder point', ' units'], ['expected_shortage', 'Expected shortage', ' units'],
]
const show = (value, suffix = '') => value == null ? 'Unavailable' : String(value) + suffix

export default function Simulator() {
  const { request } = useAuth()
  const [products, setProducts] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [revision, setRevision] = useState(0)
  const [product, setProduct] = useState('')
  const [draft, setDraft] = useState(defaults)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    let live = true
    setProducts(null); setLoadError(null)
    request('/products?active=true').then(rows => { if (live) setProducts(rows) }).catch(err => { if (live) setLoadError(err) })
    return () => { live = false }
  }, [request, revision])
  const selected = products?.find(p => String(p.id) === product)
  function reset() { setDraft(defaults()); setError(null); setResult(null) }
  async function simulate(event) {
    event.preventDefault()
    if (busy) return
    setError(null); setResult(null)
    const body = { product_id: Number(product) }
    const details = {}
    if (!selected) details.product_id = ['Select an active product.']
    for (const field of fields) {
      const raw = draft[field.key].trim()
      if (!raw) continue
      const n = Number(raw)
      if (!Number.isFinite(n) || n < field.min || n > field.max || (field.step === '1' && !Number.isInteger(n))) details[field.key] = ['Enter a value within the permitted range.']
      else body[field.key] = n
    }
    if (Object.keys(details).length) { setError({ details }); return }
    setBusy(true)
    try { setResult(await request('/simulate', { method: 'POST', body })) }
    catch (err) { setError(err) }
    finally { setBusy(false) }
  }
  return <div className="ops-page">
    <div className="page-heading"><div><h1>What-if simulator</h1><p className="muted">Compare inventory risk under different demand and supply conditions.</p></div><button className="button button-outline" disabled={busy} onClick={() => { reset(); setRevision(n => n + 1) }}><RefreshCw size={16}/>Refresh</button></div>
    <section className="panel ops-panel">
      <h2>Scenario inputs</h2><p className="muted small">Leave optional fields blank to use current product and supplier values.</p>
      <FormError error={loadError}/>
      <form className="ops-form" onSubmit={simulate}>
        <div className="ops-field"><label htmlFor="sim-product">Product</label><select id="sim-product" value={product} disabled={busy || !products} required onChange={e => { setProduct(e.target.value); reset() }}><option value="">Select product</option>{(products || []).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select><FieldError error={error} field="product_id"/></div>
        <div className="ops-fields sim-fields">{fields.map(f => <div key={f.key}><label htmlFor={'sim-'+f.key}>{f.label}</label><input id={'sim-'+f.key} type="number" min={f.min} max={f.max} step={f.step} placeholder={f.key === 'current_stock' && selected ? String(selected.current_stock) : f.key === 'buffer_days' && selected ? String(selected.buffer_days) : 'Use current value'} value={draft[f.key]} disabled={busy} onChange={e => { setDraft(old => ({...old, [f.key]: e.target.value})); setResult(null); setError(null) }}/><FieldError error={error} field={f.key}/></div>)}</div>
        {products && !products.length && <p className="muted small">No active products available.</p>}
        <FormError error={error} fieldNames={['product_id', ...fields.map(f => f.key)]}/>
        <div className="ops-actions"><button type="submit" className="button button-primary" disabled={busy || !selected}><Calculator size={16}/>{busy ? 'Calculating…' : 'Run simulation'}</button><button type="button" className="button button-outline" disabled={busy} onClick={reset}>Reset scenario</button></div>
      </form>
    </section>
    <section className="panel ops-panel">
      <h2>Scenario comparison{result ? ' — '+result.name : ''}</h2>
      {!result ? <p className="muted">Run a simulation to compare the baseline and simulated results.</p> : <>
        <div className="ops-sim-status">{[['Baseline',result.baseline],['Simulated',result.simulated]].map(([label, block]) => <div key={label}><span className="muted small">{label}</span><span className={'status-pill '+block.status}>{STATUS_LABELS[block.status] || block.status}</span><p>{block.message}</p></div>)}</div>
        <div className="ops-table-scroll"><table className="data-table ops-table sim-table"><thead><tr><th>Metric</th><th>Baseline</th><th>Simulated</th></tr></thead><tbody>{metrics.map(([key,label,suffix]) => <tr key={key}><td>{label}</td><td>{show(result.baseline[key],suffix)}</td><td>{show(result.simulated[key],suffix)}</td></tr>)}</tbody></table></div>
        {result.saved === false && <p className="ops-info"><Info size={16}/>Simulation only. No inventory records were changed.</p>}
      </>}
    </section>
  </div>
}
