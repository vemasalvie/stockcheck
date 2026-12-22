import { useEffect, useMemo, useRef } from 'react'
import Chart from 'chart.js/auto'

const FONT = 'Manrope, system-ui, sans-serif'
const COLORS = {
  SUFFICIENT: ['#a9cbb3', '#64977a'],
  REORDER: ['#f3d095', '#d5a04f'],
  STOCKOUT_RISK: ['#f0b7b1', '#c87575'],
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

function ChartCanvas({ config, label, height }) {
  const canvas = useRef(null)
  useEffect(() => {
    const chart = new Chart(canvas.current, config)
    return () => chart.destroy()
  }, [config])
  return <div className="sc-canvas" style={{ height }}><canvas ref={canvas} role="img" aria-label={label} /></div>
}

const baseOptions = () => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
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
          borderColor: '#438f81',
          backgroundColor: ({ chart }) => gradient(chart, [
            [0, 'rgba(102, 174, 155, 0.46)'],
            [1, 'rgba(102, 174, 155, 0.025)'],
          ]),
          fill: true, tension: 0.32, borderWidth: 2.5,
          pointRadius: 3, pointHoverRadius: 5, pointBorderWidth: 1.5,
          pointBackgroundColor: '#ffffff', pointBorderColor: '#438f81',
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
      [[0, '#a8bed5'], [1, '#547b9f']],
      [[0, '#c8dfc4'], [1, '#83ae82']],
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
          borderRadius: 5, borderSkipped: false, maxBarThickness: 24,
        })),
      },
      options: {
        ...options, indexAxis: horizontal ? 'y' : 'x',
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
        borderColor: '#ffffff', borderWidth: 2, borderRadius: 5, spacing: 2,
        hoverOffset: 3,
      }],
    },
    options: {
      ...baseOptions(), cutout: '72%',
      interaction: { mode: 'nearest', intersect: true },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#fff', titleColor: '#263744', bodyColor: '#263744',
          borderColor: '#dce4ea', borderWidth: 1, padding: 9,
          callbacks: { label: item => `${item.label}: ${item.raw} products` },
        },
      },
    },
  }), [counts])
  return <div className="sc-health">
    <div className="sc-donut">
      {total > 0 ? <ChartCanvas config={config} height={136} label={`Inventory health: ${STATUS_ORDER.map((status, i) => `${STATUS_LABELS[status]} ${values[i]}`).join(', ')}`} /> : <div className="sc-empty-circle" />}
      <div className="sc-donut-center" aria-hidden="true"><span>{total}</span><small>products</small></div>
    </div>
    <div className="sc-status-legend">{STATUS_ORDER.map((status, i) => <div key={status}><i style={{ background: `linear-gradient(145deg,${COLORS[status][0]},${COLORS[status][1]})` }} /><span>{STATUS_LABELS[status]}</span><span>{values[i]}</span></div>)}</div>
  </div>
}
