import { useEffect, useMemo, useRef } from 'react'
import Chart from 'chart.js/auto'

const FONT = 'Manrope, system-ui, sans-serif'
const COLORS = {
  SUFFICIENT: ['#a9c7a3', '#6d956c'],
  REORDER: ['#f5ce88', '#dda653'],
  STOCKOUT_RISK: ['#f1a59d', '#ce7d75'],
  OUT_OF_STOCK: ['#d99eaa', '#a44d60'],
  NO_FORECAST: ['#d7dfe6', '#a2b1c0'],
}
export const STATUS_LABELS = {
  SUFFICIENT: 'Sufficient',
  REORDER: 'Reorder now',
  STOCKOUT_RISK: 'Stockout risk',
  OUT_OF_STOCK: 'Out of stock',
  NO_FORECAST: 'Insufficient data',
}
export const STATUS_ORDER = ['SUFFICIENT', 'REORDER', 'STOCKOUT_RISK', 'OUT_OF_STOCK', 'NO_FORECAST']

export function formatDay(date) {
  if (!date) return '—'
  const parsed = new Date(date + 'T00:00:00')
  if (Number.isNaN(parsed.getTime())) return date
  return new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' }).format(parsed)
}

function gradient(chart, stops, horizontal = false) {
  const { ctx, chartArea: area } = chart
  if (!area) return stops[0][1]
  const fill = horizontal
    ? ctx.createLinearGradient(area.left, 0, area.right, 0)
    : ctx.createLinearGradient(0, area.top, 0, area.bottom)
  stops.forEach(([offset, color]) => fill.addColorStop(offset, color))
  return fill
}

// Choose an outside-of-plot position first; clamp the fallback to the viewport.
function tooltipPosition(rect, anchor, size, viewport, doughnut) {
  const gap = 10, margin = 8
  const w = size.width, h = size.height
  const clamp = (n, min, max) => Math.min(Math.max(n, min), Math.max(min, max))
  const x = clamp(anchor.x - w / 2, margin, viewport.width - w - margin)
  const y = clamp(anchor.y - h / 2, margin, viewport.height - h - margin)
  const above = { left: x, top: rect.top - h - gap }
  const below = { left: x, top: rect.bottom + gap }
  const right = { left: rect.right + gap, top: y }
  const left = { left: rect.left - w - gap, top: y }
  const candidates = doughnut ? [right, left, above, below] : [above, below, right, left]
  const fits = p => p.left >= margin && p.top >= margin &&
    p.left + w <= viewport.width - margin && p.top + h <= viewport.height - margin
  const valid = candidates.find(fits)
  if (valid) return valid
  // If no outside position fits, pick the least-overlapping visible location.
  const overlap = p => Math.max(0, Math.min(p.left + w, rect.right) - Math.max(p.left, rect.left)) *
    Math.max(0, Math.min(p.top + h, rect.bottom) - Math.max(p.top, rect.top))
  return candidates.map(p => ({
    left: clamp(p.left, margin, viewport.width - w - margin),
    top: clamp(p.top, margin, viewport.height - h - margin),
  })).sort((a,b) => overlap(a) - overlap(b))[0]
}

// Highlight the corresponding date or product group, behind the actual data.
const hoverGuide = {
  id: 'stockcheckHoverGuide',
  beforeDatasetsDraw(chart) {
    const active = chart.getActiveElements()
    if (!active.length || chart.config.type === 'doughnut') return
    const { ctx, chartArea: area } = chart
    if (!area) return
    const horizontal = chart.options.indexAxis === 'y'
    const scale = chart.scales[horizontal ? 'y' : 'x']
    if (!scale) return
    const index = active[0].index
    const at = scale.getPixelForValue(index)
    if (!Number.isFinite(at)) return
    ctx.save()
    ctx.beginPath()
    ctx.rect(area.left, area.top, area.right - area.left, area.bottom - area.top)
    ctx.clip()
    if (chart.config.type === 'bar') {
      const count = chart.data.labels.length || 1
      const step = (horizontal ? area.bottom - area.top : area.right - area.left) / count
      ctx.fillStyle = 'rgba(82, 130, 108, 0.085)'
      if (horizontal) ctx.fillRect(area.left, at - step / 2, area.right - area.left, step)
      else ctx.fillRect(at - step / 2, area.top, step, area.bottom - area.top)
    } else {
      ctx.strokeStyle = 'rgba(52, 109, 96, 0.42)'
      ctx.lineWidth = 1
      ctx.setLineDash([4, 4])
      ctx.beginPath()
      ctx.moveTo(at, area.top)
      ctx.lineTo(at, area.bottom)
      ctx.stroke()
    }
    ctx.restore()
  },
}

function ChartCanvas({ config, label, height, center }) {
  const canvas = useRef(null)
  useEffect(() => {
    const element = canvas.current
    if (!element) return undefined
    const pop = document.createElement('div')
    pop.className = 'sc-floating-tooltip'
    pop.setAttribute('aria-hidden', 'true')
    document.body.appendChild(pop)
    const hide = () => pop.classList.remove('is-visible')
    let contentKey = ''
    const options = config.options
    const original = options.plugins.tooltip
    const chart = new Chart(element, {
      ...config,
      plugins: [...(config.plugins || []), hoverGuide],
      options: {
        ...options,
        plugins: {
          ...options.plugins,
          tooltip: {
            ...original,
            enabled: false,
            external: ({ chart, tooltip }) => {
              if (!tooltip.opacity || !tooltip.dataPoints?.length) { hide(); return }
              const donut = chart.config.type === 'doughnut'
              const bar = chart.config.type === 'bar'
              const title = donut ? tooltip.dataPoints[0].label : (tooltip.title || []).join(' ')
              const lines = (tooltip.body || []).flatMap(item => item.lines)
              const colors = tooltip.dataPoints.map(point => donut
                ? COLORS[STATUS_ORDER[point.dataIndex]][1]
                : bar ? ['#6685a8', '#9bb786'][point.datasetIndex] : '#25877d')
              const key = JSON.stringify([title, lines, colors])
              if (key !== contentKey) {
                contentKey = key
                pop.replaceChildren()
                if (title) {
                  const heading = document.createElement('div')
                  heading.className = 'sc-tooltip-title'
                  heading.textContent = title
                  pop.appendChild(heading)
                }
                lines.forEach((line, index) => {
                  const row = document.createElement('div')
                  row.className = 'sc-tooltip-row'
                  const dot = document.createElement('span')
                  dot.className = 'sc-tooltip-key'
                  dot.style.backgroundColor = colors[index] || '#25877d'
                  const value = document.createElement('span')
                  value.textContent = line
                  row.append(dot, value)
                  pop.appendChild(row)
                })
              }
              const rect = element.getBoundingClientRect()
              const sx = rect.width / (chart.width || 1), sy = rect.height / (chart.height || 1)
              const anchor = {
                x: rect.left + tooltip.caretX * sx,
                y: rect.top + tooltip.caretY * sy,
              }
              const pos = tooltipPosition(rect, anchor, { width: pop.offsetWidth, height: pop.offsetHeight },
                { width: document.documentElement.clientWidth, height: document.documentElement.clientHeight }, donut)
              pop.style.left = Math.round(pos.left) + 'px'
              pop.style.top = Math.round(pos.top) + 'px'
              pop.classList.add('is-visible')
            },
          },
        },
      },
    })
    element.addEventListener('pointerleave', hide)
    window.addEventListener('scroll', hide, true)
    window.addEventListener('resize', hide)
    return () => {
      element.removeEventListener('pointerleave', hide)
      window.removeEventListener('scroll', hide, true)
      window.removeEventListener('resize', hide)
      chart.destroy()
      pop.remove()
    }
  }, [config])
  return <div className="sc-canvas" style={{ height }}>
    <canvas ref={canvas} role="img" aria-label={label} />
    {center != null && <div className="sc-donut-center" aria-hidden="true"><span>{center}</span><small>products</small></div>}
  </div>
}

const baseOptions = () => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 0 },
  transitions: { active: { animation: { duration: typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 160, easing: 'easeOutQuad' } } },
  font: { family: FONT },
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: '#fff',
      titleColor: '#263744',
      bodyColor: '#263744',
      borderColor: '#dce4ea',
      borderWidth: 1,
      padding: 10,
      titleFont: { family: FONT, weight: 'normal' },
      bodyFont: { family: FONT },
      callbacks: { label: context => `${context.dataset.label}: ${context.formattedValue} units` },
    },
  },
})

const ticks = () => ({ color: '#63717b', font: { family: FONT, size: 11 } })
const grid = () => ({ color: '#edf0f3', drawTicks: false })

export function SalesChart({ sales }) {
  const config = useMemo(() => {
    const options = baseOptions()
    return {
      type: 'line',
      data: {
        labels: sales.map(row => formatDay(row.date)),
        datasets: [{
          label: 'Units sold',
          data: sales.map(row => row.units),
          borderColor: '#25877d',
          backgroundColor: ({ chart }) => gradient(chart, [
            [0, 'rgba(64, 157, 143, 0.48)'],
            [1, 'rgba(64, 157, 143, 0.025)'],
          ]),
          fill: true, tension: 0.32, borderWidth: 2.5,
          pointRadius: 3, pointHoverRadius: 7, pointBorderWidth: 1.5,
          pointHoverBorderWidth: 2, pointHoverBackgroundColor: '#25877d', pointHoverBorderColor: '#ffffff',
          pointBackgroundColor: '#ffffff', pointBorderColor: '#25877d',
        }],
      },
      options: {
        ...options,
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: ticks() },
          y: { beginAtZero: true, grid: grid(), border: { display: false }, ticks: { ...ticks(), precision: 0, maxTicksLimit: 5 } },
        },
      },
    }
  }, [sales])
  if (!sales.length) return <div className="sc-empty">No sales history is available.</div>
  return <ChartCanvas config={config} height={164} label={`Daily sales in units: ${sales.map(r => `${formatDay(r.date)} ${r.units}`).join(', ')}`} />
}

export function StockChart({ products }) {
  const horizontal = products.length > 8
  const config = useMemo(() => {
    const colors = [
      [[0, '#8ba7c9'], [1, '#41668d']],
      [[0, '#d6e7be'], [1, '#96b47d']],
    ]
    const options = baseOptions()
    const axes = { category: { grid: { display: false }, border: { display: false }, ticks: { ...ticks(), maxRotation: 0, autoSkip: false } }, value: { beginAtZero: true, grid: grid(), border: { display: false }, ticks: { ...ticks(), precision: 0, maxTicksLimit: 5 } } }
    return {
      type: 'bar',
      data: {
        labels: products.map(p => p.name.split(' ').length > 1 && !horizontal ? p.name.split(' ') : p.name),
        datasets: [
          { label: 'Current stock', data: products.map(p => p.current_stock) },
          { label: 'Reorder point', data: products.map(p => p.reorder_point ?? null) },
        ].map((dataset, i) => ({
          ...dataset,
          backgroundColor: ({ chart }) => gradient(chart, colors[i], horizontal),
          hoverBackgroundColor: ({ chart }) => gradient(chart, colors[i], horizontal),
          borderRadius: 5, borderSkipped: false, maxBarThickness: 24,
          borderWidth: 0, hoverBorderWidth: 2, hoverBorderColor: i === 0 ? '#41668d' : '#6e935b',
        })),
      },
      options: {
        ...options, indexAxis: horizontal ? 'y' : 'x',
        interaction: { mode: 'index', intersect: false, axis: horizontal ? 'y' : 'x' },
        scales: horizontal ? { x: axes.value, y: axes.category } : { x: axes.category, y: axes.value },
        plugins: {
          ...options.plugins,
          tooltip: {
            ...options.plugins.tooltip,
            callbacks: {
              title: items => products[items[0].dataIndex]?.name || '',
              label: item => `${item.dataset.label}: ${item.raw == null ? 'Unavailable' : item.raw + ' units'}`,
            },
          },
        },
      },
    }
  }, [products, horizontal])
  if (!products.length) return <div className="sc-empty">No active products to compare.</div>
  return <ChartCanvas config={config} height={horizontal ? Math.max(184, products.length * 34) : 166} label={`Stock and reorder point by product: ${products.map(p => `${p.name}, stock ${p.current_stock}, reorder point ${p.reorder_point ?? 'unavailable'}`).join('; ')}`} />
}

export function HealthChart({ counts }) {
  const values = STATUS_ORDER.map(status => counts[status] ?? 0)
  const total = values.reduce((sum, value) => sum + value, 0)
  const config = useMemo(() => ({
    type: 'doughnut',
    data: {
      labels: STATUS_ORDER.map(status => STATUS_LABELS[status]),
      datasets: [{
        label: 'Products',
        data: STATUS_ORDER.map(status => counts[status] ?? 0),
        backgroundColor: ({ chart, dataIndex }) => {
          const stops = COLORS[STATUS_ORDER[dataIndex]]
          return gradient(chart, [[0, stops[0]], [1, stops[1]]])
        },
        hoverBackgroundColor: ({ chart, dataIndex }) => {
          const stops = COLORS[STATUS_ORDER[dataIndex]]
          return gradient(chart, [[0, stops[0]], [1, stops[1]]])
        },
        borderColor: '#ffffff', borderWidth: 2, borderRadius: 5, spacing: 2,
        hoverBorderColor: '#ffffff', hoverBorderWidth: 2, hoverOffset: 5,
      }],
    },
    options: {
      ...baseOptions(), cutout: '72%', layout: { padding: 7 },
      interaction: { mode: 'nearest', intersect: true },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#fff', titleColor: '#263744', bodyColor: '#263744',
          borderColor: '#dce4ea', borderWidth: 1, padding: 9,
          callbacks: { title: () => '', label: item => `${item.raw} ${item.raw === 1 ? 'product' : 'products'}` },
        },
      },
    },
  }), [counts])
  return <div className="sc-health">
    <div className="sc-donut">
      {total > 0 ? <ChartCanvas config={config} height={136} center={total} label={`Inventory health: ${STATUS_ORDER.map((status, i) => `${STATUS_LABELS[status]} ${values[i]}`).join(', ')}`} /> : <div className="sc-canvas" style={{ height: 136 }}><div className="sc-empty-circle" /><div className="sc-donut-center" aria-hidden="true"><span>0</span><small>products</small></div></div>}
    </div>
    <div className="sc-status-legend">{STATUS_ORDER.map((status, i) => <div key={status}><i style={{ background: `linear-gradient(145deg,${COLORS[status][0]},${COLORS[status][1]})` }} /><span>{STATUS_LABELS[status]}</span><span>{values[i]}</span></div>)}</div>
  </div>
}
