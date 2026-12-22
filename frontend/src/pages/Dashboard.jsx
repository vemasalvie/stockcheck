import { useEffect, useState } from 'react'
import { AlertTriangle, Boxes, Wallet } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { FormError } from '../components/FieldError'

const money = value => new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY' }).format(value / 100)
const attention = new Set(['OUT_OF_STOCK', 'STOCKOUT_RISK', 'REORDER'])
const statusLabels = {
  OUT_OF_STOCK: 'Out of stock', STOCKOUT_RISK: 'Stockout risk',
  REORDER: 'Reorder now', SUFFICIENT: 'Sufficient', NO_FORECAST: 'Insufficient data',
}

export default function Dashboard() {
  const { request, user } = useAuth()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    request('/dashboard')
      .then(result => { if (active) setData(result) })
      .catch(err => { if (active) setError(err) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [request, revision])

  function refresh() {
    setError(null)
    setLoading(true)
    setRevision(value => value + 1)
  }

  return (
    <>
      <div className="page-heading"><div><h1>Inventory overview</h1><p className="muted">Welcome, {user.name}.</p></div><button className="button button-outline" disabled={loading} onClick={refresh}>Refresh</button></div>
      {loading ? <div className="panel" role="status">Loading inventory…</div> : error ? <div className="panel"><FormError error={error} /><button className="button button-outline" onClick={refresh}>Retry</button></div> : data && <>
        <div className="metric-grid">
          <article className="metric metric-blue"><span>Total stock units</span><Boxes size={22} strokeWidth={1.5} /><h2>{data.totals.total_units.toLocaleString()}</h2></article>
          <article className="metric metric-green"><span>Inventory value</span><Wallet size={22} strokeWidth={1.5} /><h2>{money(data.totals.total_value_fen)}</h2></article>
          <article className="metric metric-amber"><span>Need attention</span><AlertTriangle size={22} strokeWidth={1.5} /><h2>{data.totals.products_needing_attention}</h2></article>
        </div>
        <section className="panel"><div className="panel-title"><h2>Restock recommendations</h2>{data.history_window && <span className="muted small">{data.history_window.start} – {data.history_window.end}</span>}</div>
          {data.products.filter(product => attention.has(product.status)).length === 0 ? <p className="muted">No products currently need attention.</p> :
            data.products.filter(product => attention.has(product.status)).map(product => <article className="alert-row" key={product.product_id}>
              <div><span>{product.name}</span><p className="muted small">{product.days_remaining == null ? 'Days remaining unavailable' : `${product.days_remaining} days left`} · {product.lead_time}-day delivery · {product.message}</p></div>
              <span className={'status-pill ' + product.status}>{statusLabels[product.status]}</span>
            </article>)}
        </section>
      </>}
    </>
  )
}
