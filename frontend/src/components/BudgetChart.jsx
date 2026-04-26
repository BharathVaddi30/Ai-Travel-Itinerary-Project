// components/BudgetChart.jsx
import React from 'react'

const SLICES = [
  { key: 'flights',       label: 'Flights',       color: '#3a6b8a' },
  { key: 'accommodation', label: 'Accommodation',  color: '#5a7a5a' },
  { key: 'food',          label: 'Food',           color: '#c8963e' },
  { key: 'activities',    label: 'Activities',     color: '#b85c38' },
  { key: 'transport',     label: 'Transport',      color: '#6a5acd' },
  { key: 'misc',          label: 'Misc',           color: '#7a8a6a' },
]

export default function BudgetChart({ breakdown, total, currency }) {
  if (!breakdown) return null

  return (
    <div style={{ background: 'var(--white)', borderRadius: 'var(--radius)', padding: 24, border: '1px solid var(--border)' }}>
      <h3 style={{ fontSize: 16, marginBottom: 20 }}>Budget Breakdown</h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {SLICES.map(({ key, label, color }) => {
          const amt = breakdown[key] || 0
          const pct = total ? Math.round((amt / total) * 100) : 0
          return (
            <div key={key}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4, fontSize: 13 }}>
                <span style={{ color: 'var(--muted)' }}>{label}</span>
                <span style={{ fontWeight: 600 }}>{currency} {amt.toLocaleString()}</span>
              </div>
              <div style={{ height: 8, background: 'var(--sand2)', borderRadius: 4, overflow: 'hidden' }}>
                <div style={{
                  height: '100%', width: `${pct}%`, background: color,
                  borderRadius: 4, transition: 'width .8s ease',
                }} />
              </div>
            </div>
          )
        })}
      </div>

      <div style={{
        marginTop: 20, paddingTop: 16, borderTop: '1px solid var(--border)',
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      }}>
        <span style={{ color: 'var(--muted)', fontSize: 13 }}>Total Estimate</span>
        <span style={{ fontSize: 20, fontWeight: 700, color: 'var(--gold)' }}>
          {currency} {total?.toLocaleString()}
        </span>
      </div>
    </div>
  )
}
