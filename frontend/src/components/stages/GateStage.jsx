// src/components/stages/GateStage.jsx
export function GateStage({ data }) {
  const { security_score, decision, blocked, reasons = [], recommendations = [] } = data

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Decision banner */}
      <div style={{
        background: blocked ? 'var(--red-dim)' : 'var(--green-dim)',
        border: `2px solid ${blocked ? 'var(--red)' : 'var(--green)'}`,
        borderRadius: 'var(--radius-lg)', padding: '28px 32px',
        textAlign: 'center',
      }}>
        <div style={{ fontSize: 48, marginBottom: 8 }}>{blocked ? '🚫' : '✅'}</div>
        <div style={{
          fontSize: 28, fontWeight: 800, fontFamily: 'var(--mono)',
          color: blocked ? 'var(--red)' : 'var(--green)',
          letterSpacing: '.1em', marginBottom: 8,
        }}>
          DEPLOYMENT {decision}
        </div>
        <div style={{ fontSize: 14, color: 'var(--text-dim)' }}>
          Security Score: <span style={{
            fontFamily: 'var(--mono)', fontWeight: 700,
            color: blocked ? 'var(--red)' : 'var(--green)',
          }}>{security_score}/100</span>
        </div>
      </div>

      {/* Reasons */}
      {reasons.length > 0 && (
        <div className="card">
          <h3 style={{ color: 'var(--red)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 12 }}>
            ❌ Block Reasons
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {reasons.map((r, i) => (
              <div key={i} style={{
                background: 'var(--red-dim)', border: '1px solid var(--red)',
                borderRadius: 'var(--radius)', padding: '10px 14px',
                fontSize: 13, color: 'var(--text)',
              }}>
                {r}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <div className="card">
          <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 12 }}>
            🔧 Remediation Steps
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {recommendations.map((r, i) => (
              <div key={i} style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                <span style={{
                  width: 22, height: 22, borderRadius: '50%', flexShrink: 0,
                  background: 'var(--accent-dim)', border: '1px solid var(--accent)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 11, fontWeight: 700, color: 'var(--accent)', fontFamily: 'var(--mono)',
                }}>{i + 1}</span>
                <p style={{ fontSize: 13, color: 'var(--text-dim)', paddingTop: 2 }}>{r}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}