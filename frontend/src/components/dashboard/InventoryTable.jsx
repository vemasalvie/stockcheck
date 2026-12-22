import { Fragment, useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { STATUS_LABELS } from './Charts'

const value = v => v == null ? '—' : v
export const money = v => v == null ? '—' : new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY' }).format(v / 100)

export default function InventoryTable({ products }) {
  const [expanded, setExpanded] = useState(null)
  return <section className="sc-panel sc-inventory">
    <div className="sc-panel-header"><h2>Inventory</h2><span className="sc-muted">{products.length} active products</span></div>
    {products.length === 0 ? <div className="sc-empty">No active inventory records.</div> :
      <table className="sc-table">
        <thead><tr><th>Product</th><th>Stock</th><th>Days left</th><th>Lead days</th><th>Reorder point</th><th>Status</th><th><span className="sc-visually-hidden">Details</span></th></tr></thead>
        <tbody>{products.map(product => {
          const visible = expanded === product.product_id
          return <Fragment key={product.product_id}>
            <tr>
              <td data-label="Product">{product.name}</td>
              <td data-label="Stock">{product.current_stock}</td>
              <td data-label="Days left">{value(product.days_remaining)}</td>
              <td data-label="Lead days">{product.lead_time}</td>
              <td data-label="Reorder point">{value(product.reorder_point)}</td>
              <td data-label="Status"><span className={'sc-badge ' + product.status}>{STATUS_LABELS[product.status] || product.status}</span></td>
              <td className="sc-detail-cell"><button type="button" className="sc-detail-button" aria-label={`${visible ? 'Hide' : 'Show'} metrics for ${product.name}`} aria-expanded={visible} onClick={() => setExpanded(visible ? null : product.product_id)}>{visible ? <ChevronUp size={17} /> : <ChevronDown size={17} />}</button></td>
            </tr>
            {visible && <tr className="sc-details"><td colSpan={7}><dl className="sc-detail-grid">
              <div><dt>Category</dt><dd>{value(product.category)}</dd></div>
              <div><dt>Supplier</dt><dd>{value(product.supplier)}</dd></div>
              <div><dt>Average daily sales</dt><dd>{value(product.average_daily_sales)} units/day</dd></div>
              <div><dt>Demand before delivery</dt><dd>{value(product.lead_time_demand)}</dd></div>
              <div><dt>Buffer days</dt><dd>{value(product.buffer_days)}</dd></div>
              <div><dt>Safety stock</dt><dd>{value(product.safety_stock)}</dd></div>
              <div><dt>Expected shortage</dt><dd>{value(product.expected_shortage)}</dd></div>
              <div><dt>Unit cost</dt><dd>{money(product.unit_cost_fen)}</dd></div>
              <div><dt>Inventory value</dt><dd>{money(product.inventory_value_fen)}</dd></div>
              <div className="sc-wide"><dt>Recommendation</dt><dd>{value(product.message)}</dd></div>
            </dl></td></tr>}
          </Fragment>
        })}</tbody>
      </table>}
  </section>
}
