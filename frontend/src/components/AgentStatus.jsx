// components/AgentStatus.jsx
import React from 'react'
import { Bot, Wrench, CheckCircle2, AlertCircle, Loader2, Zap } from 'lucide-react'

const AGENT_COLORS = {
  HotelAgent:    { bg: 'var(--sand2)', accent: '#444', label: 'Hotel' },
  ActivityAgent: { bg: 'var(--sand2)', accent: '#444', label: 'Activities' },
  FlightAgent:   { bg: 'var(--sand2)', accent: '#444', label: 'Flights' },
  BudgetAgent:   { bg: 'var(--sand2)', accent: '#444', label: 'Budget' },
  PlannerAgent:  { bg: 'var(--sand2)', accent: '#444', label: 'Planner' },
  orchestrator:  { bg: 'var(--sand2)', accent: '#444', label: 'Orchestrator' },
}

const STATUS_ICON = {
  thinking:    <Loader2 size={14} style={{ animation: 'spin 1s linear infinite' }} />,
  tool_call:   <Wrench size={14} />,
  tool_result: <CheckCircle2 size={14} />,
  done:        <CheckCircle2 size={14} />,
  error:       <AlertCircle size={14} />,
  start:       <Zap size={14} />,
  phase:       <Bot size={14} />,
  phase1_done: <CheckCircle2 size={14} />,
  complete:    <CheckCircle2 size={14} />,
}

export default function AgentStatus({ events }) {
  if (!events.length) return null

  // Show only the last 12 events to avoid clutter
  const visible = events.slice(-12)

  return (
    <div style={{
      background: 'var(--white)', borderRadius: 'var(--radius)',
      border: '1px solid var(--border)', overflow: 'hidden',
    }}>
      <div style={{
        padding: '12px 16px', borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', gap: 8,
        background: 'var(--sand2)',
      }}>
        <Bot size={16} color="var(--gold)" />
        <span style={{ fontSize: 13, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase' }}>
          Activity Log
        </span>
      </div>

      <div style={{ maxHeight: 320, overflowY: 'auto', padding: '8px 0' }}>
        {visible.map((evt, i) => {
          const theme = AGENT_COLORS[evt.agent] || AGENT_COLORS.orchestrator
          const icon  = STATUS_ICON[evt.status] || <Bot size={14} />

          return (
            <div key={i} className="fade-up" style={{
              display: 'flex', alignItems: 'flex-start', gap: 10,
              padding: '8px 16px',
              borderBottom: i < visible.length - 1 ? '1px solid var(--border)' : 'none',
              animationDelay: `${i * 30}ms`,
            }}>
              {/* Agent badge */}
              <span style={{
                display: 'inline-flex', alignItems: 'center',
                padding: '2px 8px', borderRadius: 20, fontSize: 11, fontWeight: 600,
                background: theme.bg, color: theme.accent, whiteSpace: 'nowrap', flexShrink: 0,
              }}>
                {theme.label}
              </span>

              {/* Icon + message */}
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 6, flex: 1, minWidth: 0 }}>
                <span style={{ color: theme.accent, marginTop: 2, flexShrink: 0 }}>{icon}</span>
                <span style={{ fontSize: 13, color: 'var(--muted)', wordBreak: 'break-word' }}>
                  {evt.status === 'tool_call'
                    ? <><strong style={{ color: 'var(--ink)' }}>→ {evt.tool}</strong> {JSON.stringify(evt.args || {}).slice(0, 60)}</>
                    : evt.status === 'tool_result'
                    ? <><strong style={{ color: 'var(--sage)' }}>← result</strong> {String(JSON.stringify(evt.result || {})).slice(0, 80)}</>
                    : evt.message}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
