// src/components/stages/DesignStage.jsx
import { useEffect, useRef } from 'react'

const PRIORITY_COLOR = { HIGH: 'badge-critical', MEDIUM: 'badge-high', LOW: 'badge-low' }

export function DesignStage({ data }) {
  const diagramRef = useRef(null)

  useEffect(() => {
    if (!diagramRef.current || !data.diagram) return
    import('mermaid').then(({ default: mermaid }) => {
      mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'loose' })
      const id = 'mermaid-design-' + Date.now()
      diagramRef.current.innerHTML = `<div class="mermaid" id="${id}">${data.diagram}</div>`
      mermaid.run({ nodes: [diagramRef.current.querySelector('.mermaid')] })
    })
  }, [data.diagram])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="card">
        <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 16 }}>
          🏗️ AI-Generated Architecture
        </h3>
        <div ref={diagramRef} style={{ overflow: 'auto', minHeight: 200 }} />
      </div>

      <div className="card">
        <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14, marginBottom: 16 }}>
          🛡️ Security Controls
        </h3>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
          <thead>
            <tr style={{ color: 'var(--text-muted)', fontSize: 11, textTransform: 'uppercase', letterSpacing: '.05em' }}>
              <th style={thStyle}>ID</th>
              <th style={thStyle}>Control</th>
              <th style={thStyle}>Category</th>
              <th style={thStyle}>Priority</th>
            </tr>
          </thead>
          <tbody>
            {data.controls.map(c => (
              <tr key={c.id} style={{ borderTop: '1px solid var(--border)' }}>
                <td style={tdStyle}><code style={{ color: 'var(--text-muted)' }}>{c.id}</code></td>
                <td style={tdStyle}>{c.control}</td>
                <td style={tdStyle}><span style={{ color: 'var(--text-dim)' }}>{c.category}</span></td>
                <td style={tdStyle}><span className={`badge ${PRIORITY_COLOR[c.priority] || 'badge-info'}`}>{c.priority}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

const thStyle = { textAlign: 'left', padding: '8px 12px', fontWeight: 600 }
const tdStyle = { padding: '10px 12px' }