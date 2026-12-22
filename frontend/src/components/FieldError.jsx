function asText(value) {
  if (Array.isArray(value)) return value.map(asText).filter(Boolean).join(' ')
  if (typeof value === 'string') return value
  if (value && typeof value === 'object') return Object.values(value).map(asText).filter(Boolean).join(' ')
  return ''
}

export default function FieldError({ error, field }) {
  const message = asText(error?.details?.[field])
  return message ? <span className="field-error" role="alert">{message}</span> : null
}

export function errorMessage(error, fieldNames = []) {
  if (!error) return ''
  const status = Number(error.status || error.response?.status)
  if ([502, 503, 504].includes(status) || /\b(?:502|503|504)\b/.test(error.message || '') ||
      (error instanceof TypeError && /fetch|network|load failed/i.test(error.message || '')) ||
      /failed to fetch|network error|networkerror/i.test(error.message || '')) {
    return "Can't reach the server. Is the backend running?"
  }
  const details = error.details
  if (details && typeof details === 'object' && !Array.isArray(details)) {
    const visible = new Set(fieldNames.map(field => asText(details[field])).filter(Boolean))
    const other = [...new Set(Object.entries(details)
      .filter(([key]) => !fieldNames.includes(key))
      .map(([,value]) => asText(value)).filter(message => message && !visible.has(message)))]
    if (other.length) return other.join(' ')
    if (visible.size) return ''
  }
  return asText(details) || error.message || 'Something went wrong. Try again.'
}

export function FormError({ error, fieldNames = [] }) {
  const message = errorMessage(error, fieldNames)
  return message ? <div className="error-box" role="alert">{message}</div> : null
}
