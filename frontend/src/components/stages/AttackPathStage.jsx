// src/components/stages/AttackPathStage.jsx
const SEV_BORDER = { CRITICAL: 'var(--red)', HIGH: 'var(--orange)', MEDIUM: 'var(--yellow)' }

export function AttackPathStage({ data }) {
  const { attack_paths = [], critical_count = 0, high_count = 0 } = data

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Banner */}
      {critical_count > 0 && (
        <div style={{
          background: 'var(--red-dim)', border: '1px solid var(--red)',
          borderRadius: 'var(--radius)', padding: '14px 20px',
          display: 'flex', alignItems: 'center', gap: 12,
        }}>
          <span style={{ fontSize: 22 }}>⚠️</span>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--red)', fontSize: 15 }}>
              CRITICAL ATTACK PATH DETECTED
            </div>
            <div style={{ fontSize: 13, color: 'var(--text-dim)', marginTop: 2 }}>
              {critical_count} critical and {high_count} high severity paths found. Deployment must be blocked.
            </div>
          </div>
        </div>
      )}

      {attack_paths.map(path => (
        <div key={path.id} className="card" style={{
          borderLeft: `3px solid ${SEV_BORDER[path.severity] || 'var(--border)'}`,
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 14 }}>
            <div>
              <code style={{ fontSize: 12, color: 'var(--text-muted)' }}>{path.id}</code>
              <h3 style={{ fontSize: 15, fontWeight: 600, marginTop: 4 }}>{path.title}</h3>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span style={{ fontFamily: 'var(--mono)', fontSize: 13, color: 'var(--text-dim)' }}>
                CVSS <span style={{ color: SEV_BORDER[path.severity], fontWeight: 700 }}>{path.cvss}</span>
              </span>
              <SevBadge sev={path.severity} />
            </div>
          </div>

          {/* Attack chain visualization */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 0 }}>
            {path.steps.map((step, i) => (
              <div key={i} style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', minWidth: 20 }}>
                  <div style={{
                    width: 20, height: 20, borderRadius: '50%', flexShrink: 0,
                    background: i === 0 ? 'var(--accent-dim)' : i === path.steps.length - 1 ? 'var(--red-dim)' : 'var(--surface2)',
                    border: `2px solid ${i === 0 ? 'var(--accent)' : i === path.steps.length - 1 ? 'var(--red)' : 'var(--border)'}`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 10, fontWeight: 700, color: i === 0 ? 'var(--accent)' : i === path.steps.length - 1 ? 'var(--red)' : 'var(--text-muted)',
                  }}>{i + 1}</div>
                  {i < path.steps.length - 1 && (
                    <div style={{ width: 2, height: 24, background: 'var(--border)', margin: '2px 0' }} />
                  )}
                </div>
                <p style={{ fontSize: 13, color: 'var(--text-dim)', paddingTop: 2, paddingBottom: i < path.steps.length - 1 ? 0 : 0 }}>
                  {step}
                </p>
              </div>
            ))}
          </div>

          <div style={{ display: 'flex', gap: 16, marginTop: 14, paddingTop: 14, borderTop: '1px solid var(--border)', fontSize: 12 }}>
            <span>🎯 <span style={{ color: 'var(--text-muted)' }}>Entry:</span> <span style={{ color: 'var(--text)' }}>{path.entry_point}</span></span>
            <span>💀 <span style={{ color: 'var(--text-muted)' }}>Target:</span> <span style={{ color: 'var(--red)' }}>{path.target}</span></span>
          </div>
        </div>
      ))}
    </div>
  )
}

function SevBadge({ sev }) {
  const map = { CRITICAL: 'badge-critical', HIGH: 'badge-critical', MEDIUM: 'badge-high' }
  return <span className={`badge ${map[sev] || 'badge-low'}`}>{sev}</span>
}