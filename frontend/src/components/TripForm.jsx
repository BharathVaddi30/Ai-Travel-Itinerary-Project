// components/TripForm.jsx
import React, { useState } from 'react'
import { MapPin, DollarSign, Calendar, Plane, Sliders } from 'lucide-react'

const CURRENCY_OPTIONS = ['USD','EUR','GBP','INR','JPY','AUD','CAD']

export default function TripForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    destination: '', budget: '', duration: '', currency: 'USD',
    origin: '', start_date: '', preferences: '',
  })

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!form.destination || !form.budget || !form.duration) return
    onSubmit({ ...form, budget: parseFloat(form.budget), duration: parseInt(form.duration) })
  }

  const inputStyle = {
    width: '100%', padding: '12px 16px', border: '1.5px solid var(--border)',
    borderRadius: 'var(--radius)', background: 'var(--white)', color: 'var(--ink)',
    fontSize: '15px', outline: 'none',
    transition: 'border-color .2s',
  }
  const labelStyle = {
    display: 'flex', alignItems: 'center', gap: 6,
    fontSize: '12px', fontWeight: 500, letterSpacing: '.08em',
    textTransform: 'uppercase', color: 'var(--muted)', marginBottom: 6,
  }
  const fieldWrap = { display: 'flex', flexDirection: 'column' }

  return (
    <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>

      {/* Destination */}
      <div style={fieldWrap}>
        <label style={labelStyle}><MapPin size={13} /> Destination</label>
        <input style={inputStyle} placeholder="e.g. Tokyo, Japan"
          value={form.destination} onChange={e => set('destination', e.target.value)} required />
      </div>

      {/* Budget + Currency */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 120px', gap: 12 }}>
        <div style={fieldWrap}>
          <label style={labelStyle}><DollarSign size={13} /> Total Budget</label>
          <input style={inputStyle} type="number" placeholder="3000" min="100"
            value={form.budget} onChange={e => set('budget', e.target.value)} required />
        </div>
        <div style={fieldWrap}>
          <label style={labelStyle}>Currency</label>
          <select style={inputStyle} value={form.currency} onChange={e => set('currency', e.target.value)}>
            {CURRENCY_OPTIONS.map(c => <option key={c}>{c}</option>)}
          </select>
        </div>
      </div>

      {/* Duration + Start Date */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
        <div style={fieldWrap}>
          <label style={labelStyle}><Calendar size={13} /> Duration (days)</label>
          <input style={inputStyle} type="number" placeholder="7" min="1" max="30"
            value={form.duration} onChange={e => set('duration', e.target.value)} required />
        </div>
        <div style={fieldWrap}>
          <label style={labelStyle}>Start Date</label>
          <input style={inputStyle} type="date"
            value={form.start_date} onChange={e => set('start_date', e.target.value)} />
        </div>
      </div>

      {/* Origin */}
      <div style={fieldWrap}>
        <label style={labelStyle}><Plane size={13} /> Flying From</label>
        <input style={inputStyle} placeholder="e.g. New York, London"
          value={form.origin} onChange={e => set('origin', e.target.value)} />
      </div>

      {/* Preferences */}
      <div style={fieldWrap}>
        <label style={labelStyle}><Sliders size={13} /> Preferences (optional)</label>
        <textarea style={{ ...inputStyle, resize: 'vertical', minHeight: 72 }}
          placeholder="e.g. vegetarian food, avoid touristy spots, luxury hotels…"
          value={form.preferences} onChange={e => set('preferences', e.target.value)} />
      </div>

      <button type="submit" disabled={loading} style={{
        padding: '15px', background: loading ? 'var(--muted)' : 'var(--ink)',
        color: 'var(--gold-lt)', border: 'none', borderRadius: 'var(--radius)',
        fontFamily: 'Inter, sans-serif', fontSize: '16px', fontWeight: 600,
        cursor: loading ? 'not-allowed' : 'pointer', transition: 'all .2s',
        letterSpacing: '.02em',
      }}>
        {loading ? 'Agents are planning…' : 'Generate My Itinerary →'}
      </button>
    </form>
  )
}
