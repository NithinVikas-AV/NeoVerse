// src/components/stages/RequirementStage.jsx
export function RequirementStage({ data }) {
  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14 }}>
        📋 Requirement Analysis
      </h3>
      <div style={{
        background: 'var(--surface2)', border: '1px solid var(--border)',
        borderRadius: 'var(--radius)', padding: '14px 18px',
        fontFamily: 'var(--mono)', fontSize: 14, color: 'var(--text-dim)',
        lineHeight: 1.7,
      }}>
        "{data.requirement}"
      </div>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        <Stat label="Word Count" value={data.word_count} />
        <Stat label="Components Identified" value={data.components.length} />
      </div>
      <div>
        <p style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8 }}>IDENTIFIED COMPONENTS</p>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {data.components.map(c => (
            <span key={c} className="badge badge-info">{c}</span>
          ))}
        </div>
      </div>
    </div>
  )
}

function Stat({ label, value }) {
  return (
    <div style={{
      background: 'var(--surface2)', border: '1px solid var(--border)',
      borderRadius: 'var(--radius)', padding: '10px 16px', flex: 1, minWidth: 120,
    }}>
      <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--accent)', fontFamily: 'var(--mono)' }}>{value}</div>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '.05em' }}>{label}</div>
    </div>
  )
}