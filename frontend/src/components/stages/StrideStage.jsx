// src/components/stages/StrideStage.jsx
const STRIDE_COLOR = {
  Spoofing:               '#60a5fa',
  Tampering:              '#f87171',
  Repudiation:            '#a78bfa',
  'Information Disclosure':'#fbbf24',
  'Denial of Service':    '#34d399',
  'Elevation of Privilege':'#fb923c',
}

export function StrideStage({ data }) {
  const { threats = [], stride_summary = {} } = data
  const categories = Object.keys(STRIDE_COLOR)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* STRIDE wheel summary */}
      <div className="card">
        <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 14 }}>
          🎯 STRIDE Category Breakdown
        </h3>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {categories.map(cat => {
            const hits = stride_summary[cat]?.length ?? 0
            return (
              <div key={cat} style={{
                flex: '1 1 140px',
                background: hits ? `${STRIDE_COLOR[cat]}15` : 'var(--surface2)',
                border: `1px solid ${hits ? STRIDE_COLOR[cat] : 'var(--border)'}`,
                borderRadius: 'var(--radius)', padding: '12px 14px',
                opacity: hits ? 1 : 0.45,
              }}>
                <div style={{ fontSize: 22, fontWeight: 700, color: STRIDE_COLOR[cat], fontFamily: 'var(--mono)' }}>{hits}</div>
                <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 2 }}>{cat}</div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Threat list */}
      <div className="card">
        <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 14 }}>
          🧾 Threat Details
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {threats.map((t, i) => (
            <div key={i} style={{
              background: 'var(--surface2)', border: '1px solid var(--border)',
              borderRadius: 'var(--radius)', padding: '14px 16px',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 6 }}>
                <span style={{ fontWeight: 600 }}>{t.vulnerability}</span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <span style={{
                    background: `${STRIDE_COLOR[t.stride]}20`,
                    border: `1px solid ${STRIDE_COLOR[t.stride]}`,
                    color: STRIDE_COLOR[t.stride],
                    borderRadius: 20, padding: '2px 10px', fontSize: 11,
                    fontWeight: 600, textTransform: 'uppercase',
                  }}>{t.stride}</span>
                  <SevBadge sev={t.severity} />
                </div>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-dim)', marginBottom: 4 }}>{t.description}</p>
              <code style={{ fontSize: 12, color: 'var(--text-muted)' }}>Component: {t.affected_component}</code>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function SevBadge({ sev }) {
  const map = { CRITICAL: 'badge-critical', HIGH: 'badge-critical', MEDIUM: 'badge-high' }
  return <span className={`badge ${map[sev] || 'badge-low'}`}>{sev}</span>
}