// src/components/stages/ScannerStage.jsx
const SEV_BADGE = { CRITICAL: 'badge-critical', HIGH: 'badge-critical', MEDIUM: 'badge-high', LOW: 'badge-low' }

export function ScannerStage({ data }) {
  const { semgrep = [], dependencies = [], summary = {} } = data

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Summary bar */}
      <div style={{ display: 'flex', gap: 10 }}>
        {['critical', 'high', 'medium', 'low'].map(sev => (
          <div key={sev} className="card" style={{ flex: 1, textAlign: 'center', padding: '12px 8px' }}>
            <div style={{ fontSize: 26, fontWeight: 700, fontFamily: 'var(--mono)', color: sevColor(sev) }}>
              {summary[sev] ?? 0}
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{sev}</div>
          </div>
        ))}
      </div>

      <FindingTable title="🔬 Semgrep — Source Findings" findings={semgrep} type="semgrep" />
      <FindingTable title="📦 Dependency Audit" findings={dependencies} type="dep" />
    </div>
  )
}

function FindingTable({ title, findings, type }) {
  if (!findings.length) return null
  return (
    <div className="card">
      <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 14 }}>{title}</h3>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {findings.map((f, i) => (
          <div key={i} style={{
            background: 'var(--surface2)', border: '1px solid var(--border)',
            borderRadius: 'var(--radius)', padding: '12px 16px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
              <span style={{ fontWeight: 600, fontSize: 14 }}>{f.title}</span>
              <span className={`badge ${SEV_BADGE[f.severity] || 'badge-info'}`}>{f.severity}</span>
            </div>
            <p style={{ fontSize: 13, color: 'var(--text-dim)', marginBottom: 8 }}>{f.message || `Package: ${f.package} ${f.version}`}</p>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {f.cwe && <code style={tagStyle}>{f.cwe}</code>}
              {f.cve && <code style={{ ...tagStyle, color: 'var(--orange)' }}>{f.cve}</code>}
              {f.rule_id && <code style={{ ...tagStyle, fontSize: 11 }}>{f.rule_id}</code>}
              {f.fixed_in && <code style={{ ...tagStyle, color: 'var(--green)' }}>Fix: {f.fixed_in}</code>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function sevColor(s) {
  return { critical: 'var(--red)', high: 'var(--orange)', medium: 'var(--yellow)', low: 'var(--green)' }[s] || 'var(--text)'
}

const tagStyle = {
  background: 'var(--surface)', border: '1px solid var(--border)',
  borderRadius: 4, padding: '2px 8px', fontSize: 12, color: 'var(--accent)',
  fontFamily: 'var(--mono)',
}