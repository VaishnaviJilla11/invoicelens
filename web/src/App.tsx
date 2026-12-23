import { useState } from 'react'
import type { FormEvent } from 'react'
import './product.css'

const API = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8040'

type Extracted = {
  id: string
  invoice_number: string | null
  vendor: string | null
  invoice_date: string | null
  total: number | null
  currency: string
  status: string
  field_confidence: Record<string, number>
  low_confidence_fields: string[]
}

const sample = `Invoice #INV-2048
From: Acme Services
Date: 2026-12-22
Total: INR 1250.00`

export default function App() {
  const [text, setText] = useState(sample)
  const [result, setResult] = useState<Extracted | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function extract(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API}/extract`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      if (!response.ok) throw new Error((await response.json()).detail || 'Extraction failed')
      setResult(await response.json())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Extraction failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="invoice-shell">
      <header><div className="wordmark"><span>IL</span> InvoiceLens</div><b>Document review</b></header>
      <section className="invoice-grid">
        <div className="document-pane"><div className="pane-head"><span>Source document</span><b>Text input</b></div>
          <form onSubmit={extract}>
            <textarea value={text} onChange={(event) => setText(event.target.value)} aria-label="Invoice text" />
            <button className="extract" disabled={loading || text.length < 10}>{loading ? 'Analyzing...' : 'Extract fields'}</button>
          </form>
        </div>
        <aside className="review-pane">
          <div className="pane-head"><span>Extraction review</span><b>{result ? result.status : 'Waiting'}</b></div>
          {error && <div className="error">{error}</div>}
          {result ? <div className="fields">
            {[
              ['Invoice', result.invoice_number], ['Vendor', result.vendor], ['Date', result.invoice_date],
              ['Total', result.total === null ? null : `${result.currency} ${result.total.toFixed(2)}`],
            ].map(([label, value]) => {
              const key = label === 'Invoice' ? 'invoice_number' : label === 'Vendor' ? 'vendor' : label === 'Date' ? 'invoice_date' : 'total'
              const confidence = result.field_confidence[key] ?? 0
              return <div className={`field ${confidence < 0.8 ? 'needs-review' : ''}`} key={label}><div><span>{label}</span><small>{Math.round(confidence * 100)}% confidence</small></div><b>{String(value ?? 'Not detected')}</b></div>
            })}
            <div className="review-state"><span>Workflow status</span><strong>{result.status === 'ready' ? 'Ready for approval' : 'Human review required'}</strong></div>
          </div> : <div className="empty-state"><b>Awaiting extraction</b><p>Paste invoice text, then extract the structured fields.</p></div>}
        </aside>
      </section>
    </main>
  )
}
