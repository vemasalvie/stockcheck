import { PackageCheck, TrendingUp, ShieldCheck } from 'lucide-react'
import Brand from './Brand'

export default function AuthFrame({ children }) {
  return (
    <main className="auth-shell">
      <section className="auth-intro">
        <Brand />
        <div className="intro-content">
          <div className="intro-mark"><PackageCheck size={64} strokeWidth={1.1} /></div>
          <h1>Stay one step ahead of your stock.</h1>
          <p>Track inventory and prepare for your next restock with clear, practical insights.</p>
          <div className="intro-feature"><TrendingUp size={19} /> Sales and inventory insights</div>
          <div className="intro-feature"><ShieldCheck size={19} /> Staff and administrator access</div>
        </div>
        <span className="intro-caption">Inventory management for small businesses</span>
      </section>
      <section className="auth-content"><div className="auth-card">{children}</div></section>
    </main>
  )
}
