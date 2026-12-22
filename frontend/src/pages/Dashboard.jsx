import { useEffect, useState } from 'react'
import { AlertTriangle, Boxes, CalendarDays, RefreshCw, Wallet } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { FormError } from '../components/FieldError'
import { formatDay, SalesChart, StockChart, HealthChart } from '../components/dashboard/Charts'
import ReorderPanel from '../components/dashboard/ReorderPanel'
import InventoryTable, { money } from '../components/dashboard/InventoryTable'
import '../styles/dashboard.css'

export default function Dashboard() {
  const { request } = useAuth()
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

  const period = data?.history_window
  const historyLabel = period ? `${formatDay(period.start)} – ${formatDay(period.end)} ${period.end.slice(0, 4)}` : 'No sales history'
  return (
    <div className="sc-dashboard">
      <div className="sc-heading">
        <h1>Inventory overview</h1>
        <div className="sc-heading-actions">
          <span className="sc-period"><CalendarDays size={16} strokeWidth={1.6} />{historyLabel}</span>
          <button type="button" className="button button-outline sc-refresh" onClick={refresh} disabled={loading}><RefreshCw size={15} strokeWidth={1.6} />Refresh</button>
        </div>
      </div>
      {loading ? <div className="sc-panel" role="status">Loading inventory…</div> : error ? <div className="sc-panel"><FormError error={error} /><button className="button button-outline" onClick={refresh}>Retry</button></div> : data && <>
        <div className="sc-dashboard-grid">
          <div className="sc-primary">
            <div className="sc-metrics">
              <article className="sc-metric sc-metric-blue"><span className="sc-metric-icon"><Boxes size={25} strokeWidth={1.5} /></span><div><h2>{data.totals.total_units.toLocaleString()}</h2><p>Stock units</p></div></article>
              <article className="sc-metric sc-metric-green"><span className="sc-metric-icon"><Wallet size={25} strokeWidth={1.5} /></span><div><h2>{money(data.totals.total_value_fen)}</h2><p>Inventory value</p></div></article>
              <article className="sc-metric sc-metric-amber"><span className="sc-metric-icon"><AlertTriangle size={25} strokeWidth={1.5} /></span><div><h2>{data.totals.products_needing_attention}</h2><p>Need attention</p></div></article>
            </div>
            <section className="sc-panel sc-sales">
              <div className="sc-panel-header"><div className="sc-sales-title"><h2>Daily sales</h2><span className="sc-muted">{data.daily_sales.reduce((sum, row) => sum + row.units, 0)} units sold</span></div><span className="sc-muted">{period ? `${period.days}-day history` : 'No history'}</span></div>
              <SalesChart sales={data.daily_sales} />
            </section>
            <div className="sc-charts-row">
              <section className="sc-panel sc-stock">
                <div className="sc-panel-header"><h2>Stock vs reorder point</h2></div>
                <div className="sc-chart-legend"><span><i className="sc-key-blue" />Current stock</span><span><i className="sc-key-green" />Reorder point</span></div>
                <StockChart products={data.products} />
              </section>
              <section className="sc-panel sc-health-panel">
                <div className="sc-panel-header"><h2>Stock health</h2></div>
                <HealthChart counts={data.totals.status_counts} />
              </section>
            </div>
          </div>
          <ReorderPanel products={data.products} />
          <InventoryTable products={data.products} />
        </div>
      </>}
    </div>
  )
}
