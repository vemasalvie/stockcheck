import { AlertCircle, ArrowUpRight, Clock3, Package } from 'lucide-react'
import { STATUS_LABELS } from './Charts'

const RISK_ORDER = { OUT_OF_STOCK: 0, STOCKOUT_RISK: 1, REORDER: 2 }

// Estimate when stock reaches the server-computed reorder threshold.
// Round up to whole days so “within N days” covers the estimated crossing time.
function daysUntilReorder(product) {
  if (product.status !== 'SUFFICIENT' || !Number.isFinite(product.reorder_point) ||
      !Number.isFinite(product.average_daily_sales) || product.average_daily_sales <= 0) return null
  return Math.max(0, Math.ceil((product.current_stock - product.reorder_point) / product.average_daily_sales))
}

export default function ReorderPanel({ products }) {
  const priorities = products.filter(p => Object.hasOwn(RISK_ORDER, p.status))
    .sort((a, b) => RISK_ORDER[a.status] - RISK_ORDER[b.status] || (a.days_remaining ?? Infinity) - (b.days_remaining ?? Infinity))
  const upcoming = products.map(product => ({ product, days: daysUntilReorder(product) }))
    .filter(item => item.days !== null)
    .sort((a, b) => a.days - b.days)
  return (
    <aside className="sc-panel sc-reorder">
      <div className="sc-panel-header"><h2>Reorder priorities</h2><span className="sc-count">{priorities.length}</span></div>
      {!priorities.length ? <div className="sc-empty">No products need immediate restocking.</div> :
        <div className="sc-priority-list">{priorities.map(product =>
          <article key={product.product_id} className={'sc-priority ' + (product.status === 'REORDER' ? 'sc-warning' : 'sc-critical')}>
            <div className="sc-priority-title"><Package size={18} strokeWidth={1.6} /><span>{product.name}</span></div>
            <span className={'sc-badge ' + product.status}>{product.status === 'OUT_OF_STOCK' ? 'Out of stock' : 'Order now'}</span>
            <p>{product.days_remaining == null ? 'No days estimate' : `${product.days_remaining} days left`} · {product.lead_time}-day delivery</p>
            {product.expected_shortage > 0 && <p className="sc-shortage"><AlertCircle size={14} />{product.expected_shortage} units short</p>}
            <p className="sc-priority-message">{product.message || STATUS_LABELS[product.status]}</p>
          </article>
        )}</div>}
      <div className="sc-upcoming">
        <div className="sc-panel-header"><h2>Coming up</h2><Clock3 size={17} strokeWidth={1.6} /></div>
        {upcoming.length === 0 ? <p className="sc-empty">No upcoming reorder estimates.</p> : <div className="sc-upcoming-list">{upcoming.map(({ product, days }) => <div className="sc-upcoming-row" key={product.product_id}><Package size={17} strokeWidth={1.5} /><span>{product.name}</span><span className="sc-upcoming-days">{days === 0 ? 'Within 24h' : `Within ${days} day${days === 1 ? '' : 's'}`}</span></div>)}</div>}
        <p className="sc-footnote"><ArrowUpRight size={14} strokeWidth={1.5} />Estimated time to reorder point, rounded up to whole days using the current daily sales rate. Not a guaranteed delivery date.</p>
      </div>
    </aside>
  )
}
