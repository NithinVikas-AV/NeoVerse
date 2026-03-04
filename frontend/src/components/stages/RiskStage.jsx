// src/components/stages/RiskStage.jsx
const DREAD_KEYS = ['damage', 'reproducibility', 'exploitability', 'affected_users', 'discoverability']

export function RiskStage({ data }) {
  const { scores = [], overall_score, overall_risk } = data

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Overall score meter */}
      <div className="card" style={{ textAlign: 'center', padding: '28px' }}>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '.08em', marginBottom: 12 }}>
          Overall Security Score
        </div>
        <ScoreGauge score={overall_score} risk={overall_risk} size="lg" />
      </div>

      {/* Per-finding DREAD breakdown */}
      {scores.map(s => (
        <div key={s.id} className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 16 }}>
            <div>
              <code style={{ fontSize: 12, color: 'var(--text-muted)' }}>{s.id}</code>
              <h3 style={{ fontSize: 14, fontWeight: 600, marginTop: 4 }}>{s.title}</h3>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span style={{ fontFamily: 'var(--mono)', color: 'var(--text-dim)', fontSize: 13 }}>
                DREAD <span style={{ color: 'var(--orange)', fontWeight: 700 }}>{s.dread_score}</span>
              </span>
              <span style={{ fontFamily: 'var(--mono)', color: 'var(--text-dim)', fontSize: 13 }}>
                Exploit <span style={{ color: 'var(--red)', fontWeight: 700 }}>{s.exploitability_score}</span>
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {DREAD_KEYS.map(k => (
              <div key={k} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <span style={{ width: 140, fontSize: 12, color: 'var(--text-muted)', textTransform: 'capitalize' }}>
                  {k.replace('_', ' ')}
                </span>
                <div style={{ flex: 1, height: 6, background: 'var(--surface2)', borderRadius: 3, overflow: 'hidden' }}>
                  <div style={{
                    height: '100%', width: `${s.dread[k] * 10}%`,
                    background: s.dread[k] >= 8 ? 'var(--red)' : s.dread[k] >= 6 ? 'var(--orange)' : 'var(--yellow)',
                    borderRadius: 3, transition: 'width .4s ease',
                  }} />
                </div>
                <span style={{ width: 24, fontFamily: 'var(--mono)', fontSize: 13, fontWeight: 600, color: 'var(--text)' }}>
                  {s.dread[k]}
                </span>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

export function ScoreGauge({ score, risk, size = 'sm' }) {
  const isLg = size === 'lg'
  const color = score >= 80 ? 'var(--green)' : score >= 60 ? 'var(--yellow)' : score >= 40 ? 'var(--orange)' : 'var(--red)'

  return (
    <div style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
      <div style={{
        fontSize: isLg ? 64 : 36,
        fontWeight: 800, fontFamily: 'var(--mono)',
        color,
        textShadow: `0 0 ${isLg ? 40 : 20}px ${color}66`,
      }}>{score}</div>
      <span className={`badge ${risk === 'CRITICAL' ? 'badge-critical' : risk === 'HIGH' ? 'badge-critical' : risk === 'MEDIUM' ? 'badge-high' : 'badge-low'}`}>
        {risk}
      </span>
    </div>
  )
}