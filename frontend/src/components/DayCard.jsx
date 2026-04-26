// components/DayCard.jsx
import React, { useState } from 'react'
import { ChevronDown, ChevronUp, Clock, Utensils, Lightbulb, Bed } from 'lucide-react'

const TYPE_COLORS = {
  sightseeing: '#3a6b8a', culture: '#5a7a5a', food: '#c8963e',
  adventure: '#b85c38', relaxation: '#6a5acd', transport: '#7a8a6a',
}

export default function DayCard({ day, index, currency }) {
  const [open, setOpen] = useState(index === 0)

  return (
    <div className="fade-up" style={{
      background: 'var(--white)', borderRadius: 'var(--radius)',
      border: '1px solid var(--border)', overflow: 'hidden',
      animationDelay: `${index * 80}ms`, boxShadow: open ? 'var(--shadow)' : 'none',
      transition: 'box-shadow .3s',
    }}>
      {/* Header */}
      <button onClick={() => setOpen(o => !o)} style={{
        width: '100%', padding: '18px 20px', background: 'none', border: 'none',
        cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 14,
        textAlign: 'left',
      }}>
        <div style={{
          width: 40, height: 40, borderRadius: '50%', background: 'var(--ink)',
          color: 'var(--gold-lt)', display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontWeight: 700, fontSize: 16, flexShrink: 0,
        }}>{day.day}</div>

        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 17, fontWeight: 600, color: 'var(--ink)' }}>
            {day.title}
          </div>
          <div style={{ fontSize: 13, color: 'var(--muted)', marginTop: 2 }}>{day.theme}</div>
        </div>

        <div style={{ textAlign: 'right', flexShrink: 0 }}>
          <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--ink)' }}>
            {currency} {(day.daily_total || day.dailyTotal || 0).toLocaleString()}
          </div>
          <div style={{ fontSize: 11, color: 'var(--muted)' }}>est. daily</div>
        </div>

        <span style={{ color: 'var(--muted)', marginLeft: 4 }}>
          {open ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </span>
      </button>

      {/* Body */}
      {open && (
        <div style={{ padding: '0 20px 20px', borderTop: '1px solid var(--border)' }}>

          {/* Hotel */}
          {day.accommodation && (
            <div style={{
              marginTop: 16, display: 'flex', alignItems: 'flex-start', gap: 10,
              padding: 12, background: 'var(--sand2)', borderRadius: 8,
            }}>
              <Bed size={16} color="var(--sage)" style={{ marginTop: 2, flexShrink: 0 }} />
              <div>
                <div style={{ fontSize: 13, fontWeight: 600 }}>{day.accommodation.name}</div>
                <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>
                  {currency} {day.accommodation.price_per_night || day.accommodation.pricePerNight}/night
                  {day.accommodation.notes && ` · ${day.accommodation.notes}`}
                </div>
              </div>
            </div>
          )}

          {/* Activities */}
          {day.activities?.length > 0 && (
            <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
              {day.activities.map((act, i) => (
                <div key={i} style={{ display: 'flex', gap: 10 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                    <div style={{
                      width: 8, height: 8, borderRadius: '50%', marginTop: 6, flexShrink: 0,
                      background: TYPE_COLORS[act.type] || 'var(--gold)',
                    }} />
                    {i < day.activities.length - 1 && (
                      <div style={{ width: 1, flex: 1, background: 'var(--border)', marginTop: 4 }} />
                    )}
                  </div>
                  <div style={{ paddingBottom: 10 }}>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                      <span style={{ fontSize: 12, color: 'var(--muted)' }}>
                        <Clock size={11} style={{ verticalAlign: 'middle', marginRight: 3 }} />
                        {act.time}
                      </span>
                      <span style={{
                        fontSize: 11, padding: '1px 6px', borderRadius: 10,
                        background: TYPE_COLORS[act.type] + '22', color: TYPE_COLORS[act.type] || 'var(--gold)',
                        fontWeight: 600, textTransform: 'capitalize',
                      }}>{act.type}</span>
                    </div>
                    <div style={{ fontSize: 14, fontWeight: 600, marginTop: 3 }}>{act.activity}</div>
                    <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>{act.description}</div>
                    <div style={{ fontSize: 12, color: 'var(--terra)', marginTop: 3 }}>
                      {currency} {act.cost} · {act.duration}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Meals */}
          {day.meals && (
            <div style={{
              marginTop: 16, padding: 12, background: 'var(--sand2)',
              borderRadius: 8, border: '1px solid var(--border)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8, fontSize: 12, fontWeight: 700, color: 'var(--muted)' }}>
                <Utensils size={13} /> Meals
              </div>
              {['breakfast', 'lunch', 'dinner'].map(meal => day.meals[meal] && (
                <div key={meal} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '3px 0' }}>
                  <span style={{ color: 'var(--muted)', textTransform: 'capitalize' }}>{meal}</span>
                  <span>{day.meals[meal].suggestion} · <strong>{currency} {day.meals[meal].cost}</strong></span>
                </div>
              ))}
            </div>
          )}

          {/* Insider Tip */}
          {(day.insider_tip || day.insiderTip) && (
            <div style={{
              marginTop: 14, display: 'flex', gap: 8, padding: 12,
              background: 'var(--sand2)', borderRadius: 8, borderLeft: '3px solid var(--border)',
            }}>
              <Lightbulb size={14} color="var(--sky)" style={{ flexShrink: 0, marginTop: 2 }} />
              <p style={{ fontSize: 12, color: 'var(--muted)', fontStyle: 'italic' }}>
                {day.insider_tip || day.insiderTip}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
