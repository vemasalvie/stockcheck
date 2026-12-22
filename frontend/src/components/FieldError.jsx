export default function FieldError({ error, field }) {
  const message = error?.details?.[field]
  if (!message) return null
  return <span className="field-error" role="alert">{Array.isArray(message) ? message.join(' ') : String(message)}</span>
}

export function FormError({ error }) {
  if (!error) return null
  const details = error.details
  const message = details?.detail || (details && Object.values(details).flat().filter(v => typeof v === 'string').join(' ')) || error.message || 'Something went wrong. Try again.'
  return <div className="error-box" role="alert">{String(message)}</div>
}
