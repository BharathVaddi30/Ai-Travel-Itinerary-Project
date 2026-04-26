// App.jsx
import React, { useState, useRef, useEffect } from 'react'
import { RefreshCw } from 'lucide-react'
import TripForm from './components/TripForm.jsx'
import DayCard from './components/DayCard.jsx'
import BudgetChart from './components/BudgetChart.jsx'

const API_BASE = '/api'

export default function App() {
  const [loading, setLoading]     = useState(false)
  const [itinerary, setItinerary] = useState(null)
  const [meta, setMeta]           = useState(null)
  const [error, setError]         = useState(null)
  const esRef = useRef(null)

  useEffect(() => () => esRef.current?.close(), [])

  const handleSubmit = async (formData) => {
    setLoading(true)
    setItinerary(null)
    setMeta(null)
    setError(null)
    esRef.current?.close()

    try {
      const resp = await fetch(`${API_BASE}/itinerary/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      })

      if (!resp.ok) {
        const err = await resp.json()
        throw new Error(err.detail || 'Server error')
      }

      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const processChunk = (chunk) => {
        buffer += chunk
        const lines = buffer.split('\n')
        buffer = lines.pop()

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const raw = line.slice(6).trim()
            if (!raw || raw === '[DONE]') continue
            try {
              const event = JSON.parse(raw)
              if (event.status === 'complete' && event.data) {
                setItinerary(event.data.itinerary)
                setMeta(event.data.meta)
                setLoading(false)
              } else if (event.status === 'error') {
                setError(event.message)
                setLoading(false)
              }
            } catch { /* ignore parse errors */ }
          }
        }
      }

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        processChunk(decoder.decode(value, { stream: true }))
      }
      setLoading(false)

    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  const reset = () => {
    setItinerary(null)
    setMeta(null)
    setError(null)
  }

  return (
    <div style={{ minHeight: '100vh', background: 'var(--sand)' }}>

      {/* Header */}
      <header style={{
        background: 'var(--white)',
        padding: '18px 28px',
        borderBottom: '1px solid var(--border)',
      }}>
        <div style={{ maxWidth: 1100, margin: '0 auto' }}>
          <h1 style={{ fontSize: 20, fontWeight: 700, letterSpacing: '-.01em' }}>
            Travel Planner
          </h1>
        </div>
      </header>

      <main style={{ maxWidth: 1100, margin: '0 auto', padding: '40px 20px' }}>

        {/* ── Form / Loading / Error view ── */}
        {!itinerary && (
          <div style={{ maxWidth: 480, margin: '0 auto' }}>

            {/* Error banner */}
            {error && (
              <div style={{
                marginBottom: 20, padding: '14px 18px',
                background: 'var(--sand2)', borderRadius: 'var(--radius)',
                color: 'var(--terra)', border: '1px solid var(--border)',
                fontSize: 14,
              }}>
                {error}
              </div>
            )}

            {/* Loading overlay */}
            {loading ? (
              <div style={{
                background: 'var(--white)', borderRadius: 'var(--radius)',
                padding: '56px 32px', boxShadow: 'var(--shadow)',
                border: '1px solid var(--border)', textAlign: 'center',
              }}>
                {/* Animated dots */}
                <div style={{ display: 'flex', justifyContent: 'center', gap: 8, marginBottom: 24 }}>
                  {[0, 1, 2].map(i => (
                    <span key={i} style={{
                      width: 10, height: 10, borderRadius: '50%',
                      background: 'var(--ink)',
                      animation: 'pulse 1.2s ease-in-out infinite',
                      animationDelay: `${i * 0.2}s`,
                      display: 'inline-block',
                    }} />
                  ))}
                </div>
                <p style={{ fontWeight: 600, fontSize: 16, color: 'var(--ink)', marginBottom: 6 }}>
                  Generating your itinerary
                </p>
                <p style={{ fontSize: 13, color: 'var(--muted)' }}>
                  This may take 20–40 seconds…
                </p>
              </div>
            ) : (
              /* Form */
              <div style={{
                background: 'var(--white)', borderRadius: 'var(--radius)',
                padding: 32, boxShadow: 'var(--shadow)', border: '1px solid var(--border)',
              }}>
                <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 24 }}>
                  Plan Your Trip
                </h2>
                <TripForm onSubmit={handleSubmit} loading={loading} />
              </div>
            )}
          </div>
        )}

        {/* ── Itinerary view ── */}
        {itinerary && (
          <div>
            {/* Itinerary header */}
            <div className="fade-up" style={{
              marginBottom: 28, display: 'flex', alignItems: 'flex-start',
              justifyContent: 'space-between', flexWrap: 'wrap', gap: 12,
            }}>
              <div>
                <h2 style={{ fontSize: 'clamp(22px, 4vw, 34px)', fontWeight: 700 }}>
                  {itinerary.title}
                </h2>
                <p style={{ color: 'var(--muted)', marginTop: 4, fontSize: 14 }}>
                  {itinerary.duration} days · {meta?.currency} {meta?.budget?.toLocaleString()} budget
                </p>
              </div>
              <button onClick={reset} style={{
                display: 'flex', alignItems: 'center', gap: 6, padding: '10px 18px',
                background: 'var(--ink)', color: 'var(--white)', border: 'none',
                borderRadius: 'var(--radius)', cursor: 'pointer', fontSize: 14, fontWeight: 500,
              }}>
                <RefreshCw size={14} /> New Trip
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: 24, alignItems: 'start' }}>
              {/* Days */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {itinerary.days?.map((day, i) => (
                  <DayCard key={i} day={day} index={i} currency={meta?.currency || 'USD'} />
                ))}
              </div>

              {/* Sidebar */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16, position: 'sticky', top: 20 }}>
                <BudgetChart
                  breakdown={itinerary.budget_breakdown || itinerary.budgetBreakdown}
                  total={itinerary.total_budget_estimate || itinerary.totalBudgetEstimate}
                  currency={meta?.currency || 'USD'}
                />

                {/* Tips */}
                {itinerary.tips?.length > 0 && (
                  <div className="fade-up" style={{
                    background: 'var(--white)', borderRadius: 'var(--radius)',
                    padding: 20, border: '1px solid var(--border)',
                  }}>
                    <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 14 }}>
                      Insider Tips
                    </h3>
                    {itinerary.tips.map((tip, i) => (
                      <p key={i} style={{
                        fontSize: 13, color: 'var(--muted)', marginBottom: 10,
                        paddingLeft: 12, borderLeft: '2px solid var(--border)',
                      }}>
                        {tip}
                      </p>
                    ))}
                  </div>
                )}

                {/* Flights */}
                {itinerary.flight_recommendations?.length > 0 && (
                  <div className="fade-up" style={{
                    background: 'var(--white)', borderRadius: 'var(--radius)',
                    padding: 20, border: '1px solid var(--border)',
                  }}>
                    <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 12 }}>
                      Flights
                    </h3>
                    {itinerary.flight_recommendations.map((f, i) => (
                      <div key={i} style={{
                        padding: '8px 0',
                        borderBottom: i < itinerary.flight_recommendations.length - 1 ? '1px solid var(--border)' : 'none',
                        fontSize: 13,
                      }}>
                        <strong>{f.airline}</strong> · {meta?.currency} {f.estimated_price || f.estimatedPrice}
                        {f.notes && <p style={{ color: 'var(--muted)', marginTop: 2 }}>{f.notes}</p>}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
