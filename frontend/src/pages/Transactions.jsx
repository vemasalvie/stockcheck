import { useEffect, useRef, useState } from 'react'
import { RefreshCw, ArrowUpRight, ArrowDownLeft } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import FieldError, { FormError } from '../components/FieldError'
import '../styles/operations.css'
import PaginatedList from '../components/PaginatedList'

const MAX = 2147483647
const fields = ['product_id', 'type', 'quantity', 'transaction_date']
const today = () => {
  const d = new Date()
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-')
}

export default function Transactions() {
  const { request } = useAuth()
  const [products, setProducts] = useState(null)
  const [history, setHistory] = useState(null)
  const [productError, setProductError] = useState(null)
  const [historyError, setHistoryError] = useState(null)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const submitting = useRef(false)
  const [revision, setRevision] = useState(0)
  const [productId, setProductId] = useState('')
  const [type, setType] = useState('SALE')
  const [quantity, setQuantity] = useState('')
  const [date, setDate] = useState(today)
  const [filterProduct, setFilterProduct] = useState('')
  const [mine, setMine] = useState(false)

  useEffect(() => {
    let live = true
    setProducts(null); setProductError(null)
    request('/products').then(items => { if (live) setProducts(items) })
      .catch(err => { if (live) setProductError(err) })
    return () => { live = false }
  }, [request, revision])
  useEffect(() => {
    let live = true
    const query = new URLSearchParams({ mine: String(mine) })
    if (filterProduct) query.set('product_id', filterProduct)
    setHistory(null); setHistoryError(null)
    request('/transactions?' + query).then(items => { if (live) setHistory(items) })
      .catch(err => { if (live) setHistoryError(err) })
    return () => { live = false }
  }, [request, revision, filterProduct, mine])

  const activeProducts = (products || []).filter(item => item.active)
  const selected = activeProducts.find(item => String(item.id) === productId)
  const q = Number(quantity)
  const validQuantity = quantity.trim() !== '' && Number.isInteger(q) && q >= 1 && q <= MAX
  const after = selected && validQuantity ? selected.current_stock + (type === 'SALE' ? -q : q) : null
  const validAfter = after !== null && after >= 0 && after <= MAX

  async function submit(event) {
    event.preventDefault()
    // Unlike state, the ref changes synchronously before another click can submit.
    if (submitting.current || busy) return
    submitting.current = true
    try {
      setError(null); setNotice('')
      const details = {}
      if (!selected) details.product_id = ['Select an active product.']
      if (!validQuantity) details.quantity = ['Enter a positive whole quantity.']
      else if (selected && !validAfter) details.quantity = [type === 'SALE' ? 'Quantity exceeds current stock.' : 'Stock exceeds the supported maximum.']
      if (!date) details.transaction_date = ['Select a transaction date.']
      if (Object.keys(details).length) { setError({ details }); return }
      setBusy(true)
      await request('/transactions', { method: 'POST', body: { product_id: Number(productId), type, quantity: q, transaction_date: date } })
      setNotice(type === 'SALE' ? 'Sale recorded successfully.' : 'Restock recorded successfully.')
      setQuantity('')
      setRevision(n => n + 1)
    } catch (err) {
      setError(err)
      setRevision(n => n + 1)
    } finally {
      submitting.current = false
      setBusy(false)
    }
  }

  return <div className="ops-page">
    <div className="page-heading"><div><h1>Transactions</h1><p className="muted">Record inventory movements and review transaction history.</p></div><button className="button button-outline" disabled={busy} onClick={() => setRevision(n => n + 1)}><RefreshCw size={16} />Refresh</button></div>
    {notice && <p className="success-box" role="status">{notice}</p>}
    <section className="panel ops-panel">
      <h2>Record transaction</h2>
      <FormError error={productError} />
      <form className="ops-form" onSubmit={submit}>
        <div className="ops-switch" role="group" aria-label="Transaction type">
          <button type="button" className={type === 'SALE' ? 'selected' : ''} aria-pressed={type === 'SALE'} disabled={busy} onClick={() => { setType('SALE'); setError(null) }}><ArrowUpRight size={17} />Sale</button>
          <button type="button" className={type === 'RESTOCK' ? 'selected' : ''} aria-pressed={type === 'RESTOCK'} disabled={busy} onClick={() => { setType('RESTOCK'); setError(null) }}><ArrowDownLeft size={17} />Restock</button>
        </div>
        <FieldError error={error} field="type" />
        <div className="ops-fields">
          <div><label htmlFor="tx-product">Product</label><select id="tx-product" required value={productId} disabled={busy || !products} onChange={e => { setProductId(e.target.value); setError(null) }}><option value="">Select product</option>{activeProducts.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select><FieldError error={error} field="product_id" /></div>
          <div><label htmlFor="tx-quantity">Quantity (units)</label><input id="tx-quantity" type="number" step="1" min="1" max={MAX} value={quantity} required disabled={busy} onChange={e => { setQuantity(e.target.value); setError(null) }}/><FieldError error={error} field="quantity" /></div>
          <div><label htmlFor="tx-date">Transaction date</label><input id="tx-date" type="date" required value={date} disabled={busy} onChange={e => { setDate(e.target.value); setError(null) }}/><FieldError error={error} field="transaction_date" /></div>
        </div>
        <div className="ops-preview"><div><span>Current stock</span><strong>{selected?.current_stock ?? '—'}</strong></div><div><span>Estimated stock after</span><strong>{validAfter ? after : '—'}</strong></div></div>
        {selected && validQuantity && !validAfter && !error?.details?.quantity && <p className="field-error">Quantity would take stock outside the permitted range.</p>}
        {products && !activeProducts.length && <p className="muted small">No active products available.</p>}
        <FormError error={error} fieldNames={fields} />
        <button className="button button-primary" type="submit" disabled={busy || !products || !selected || !validQuantity || !validAfter}>{busy ? 'Recording…' : type === 'SALE' ? 'Record sale' : 'Record restock'}</button>
      </form>
    </section>
    <section className="panel ops-panel">
      <div className="ops-heading"><h2>Transaction history</h2><span className="muted small">{history?.length ?? '—'} records</span></div>
      <div className="ops-filters">
        <div><label htmlFor="history-product">Product</label><select id="history-product" value={filterProduct} onChange={e => setFilterProduct(e.target.value)}><option value="">All products</option>{(products || []).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></div>
        <label className="ops-check"><input type="checkbox" checked={mine} onChange={e => setMine(e.target.checked)}/>My transactions only</label>
        <button type="button" className="button button-outline" onClick={() => { setFilterProduct(''); setMine(false) }}>Clear filters</button>
      </div>
      {historyError ? <FormError error={historyError} /> : !history ? <p role="status" className="muted">Loading history…</p> : !history.length ? <p className="muted">No transactions found.</p> :
        <PaginatedList items={history} label="Transaction history">{pageRows => <div className="ops-table-scroll"><table className="data-table ops-table"><thead><tr><th>Date</th><th>Product</th><th>Type</th><th>Quantity</th><th>Recorded by</th></tr></thead><tbody>{pageRows.map(t => <tr key={t.id}><td>{t.transaction_date}</td><td>{t.product_name}</td><td><span className={'ops-tag '+(t.type === 'SALE' ? 'sale' : 'restock')}>{t.type === 'SALE' ? 'Sale' : 'Restock'}</span></td><td>{t.type === 'SALE' ? '−' : '+'}{t.quantity}</td><td>{t.user_name}</td></tr>)}</tbody></table></div>}</PaginatedList>}
    </section>
  </div>
}
