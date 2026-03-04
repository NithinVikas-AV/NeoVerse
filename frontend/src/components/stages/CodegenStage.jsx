// src/components/stages/CodegenStage.jsx
import { useState } from 'react'

export function CodegenStage({ data }) {
  const [copied, setCopied] = useState(false)

  const copy = () => {
    navigator.clipboard.writeText(data.code)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h3 style={{ color: 'var(--accent)', fontFamily: 'var(--mono)', fontSize: 14 }}>
          💻 AI-Generated Secure Code
        </h3>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span className="badge badge-info">{data.language}</span>
          <code style={{ fontSize: 12, color: 'var(--text-muted)' }}>{data.filename}</code>
          <button onClick={copy} style={copyBtnStyle}>
            {copied ? '✓ Copied' : 'Copy'}
          </button>
        </div>
      </div>

      <div style={{
        background: '#0d1117', border: '1px solid var(--border)',
        borderRadius: 'var(--radius)', overflow: 'auto',
        maxHeight: 480,
      }}>
        <pre style={{
          padding: '20px', margin: 0,
          fontFamily: 'var(--mono)', fontSize: 13,
          color: '#c9d1d9', lineHeight: 1.7,
          whiteSpace: 'pre-wrap', wordBreak: 'break-word',
        }}>
          {data.code}
        </pre>
      </div>
    </div>
  )
}

const copyBtnStyle = {
  background: 'var(--accent-dim)', border: '1px solid var(--accent)',
  color: 'var(--accent)', borderRadius: 'var(--radius)',
  padding: '4px 12px', fontSize: 12, cursor: 'pointer',
  fontFamily: 'var(--mono)',
}