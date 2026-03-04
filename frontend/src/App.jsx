// src/App.jsx
import { useState } from 'react'
import { usePipeline, STAGES } from './hooks/usePipeline'
import { PipelineSidebar } from './components/Pipeline/PipelineSidebar'
import { RequirementStage } from './components/stages/RequirementStage'
import { DesignStage }      from './components/stages/DesignStage'
import { CodegenStage }     from './components/stages/CodegenStage'
import { ScannerStage }     from './components/stages/ScannerStage'
import { StrideStage }      from './components/stages/StrideStage'
import { AttackPathStage }  from './components/stages/AttackPathStage'
import { RiskStage }        from './components/stages/RiskStage'
import { GateStage }        from './components/stages/GateStage'

const STAGE_COMPONENTS = {
  requirement: RequirementStage,
  design:      DesignStage,
  codegen:     CodegenStage,
  scanner:     ScannerStage,
  stride:      StrideStage,
  attackpath:  AttackPathStage,
  risk:        RiskStage,
  gate:        GateStage,
}

const EXAMPLE_REQUIREMENTS = [
  'Build a secure login API with JWT authentication and rate limiting',
  'Create a REST API for a payment processing service with PCI compliance',
  'Design a user management system with role-based access control',
]

export default function App() {
  const { status, results, error, activeStage, run, reset } = usePipeline()
  const [requirement,    setRequirement]    = useState('')
  const [selectedStage,  setSelectedStage]  = useState('gate')

  const handleRun = (e) => {
    e.preventDefault()
    if (requirement.trim().length < 10) return
    run(requirement)
    setSelectedStage('requirement')
  }

  const handleReset = () => {
    reset()
    setRequirement('')
    setSelectedStage('gate')
  }

  // Auto-advance selected stage when pipeline completes
  const displayStage = results ? selectedStage : activeStage

  const StageComponent = displayStage && STAGE_COMPONENTS[displayStage]
  const stageData      = results?.stages?.[displayStage]

  return (
    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      {/* Header */}
      <header style={{
        borderBottom: '1px solid var(--border)',
        background: 'var(--surface)',
        padding: '0 32px',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        height: 56, flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontSize: 22 }}>🛡️</span>
          <span style={{ fontWeight: 700, fontSize: 17, letterSpacing: '-.01em' }}>SecureFlow</span>
          <span style={{
            fontFamily: 'var(--mono)', fontSize: 11, color: 'var(--text-muted)',
            background: 'var(--surface2)', border: '1px solid var(--border)',
            borderRadius: 4, padding: '2px 8px',
          }}>AI-Driven Secure SDLC</span>
        </div>

        {results && (
          <button onClick={handleReset} style={{
            background: 'transparent', border: '1px solid var(--border)',
            color: 'var(--text-muted)', borderRadius: 'var(--radius)',
            padding: '6px 14px', cursor: 'pointer', fontSize: 13,
          }}>
            ↩ New Analysis
          </button>
        )}
      </header>

      {/* Main */}
      <main style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        {/* Input form — shown when idle or error */}
        {(status === 'idle' || status === 'error') && (
          <div style={{
            flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center',
            padding: '40px 24px',
          }}>
            <div style={{ maxWidth: 640, width: '100%' }}>
              {/* Hero */}
              <div style={{ textAlign: 'center', marginBottom: 36 }}>
                <div style={{ fontSize: 52, marginBottom: 12 }}>🛡️</div>
                <h1 style={{ fontSize: 28, fontWeight: 800, marginBottom: 8, letterSpacing: '-.02em' }}>
                  SecureFlow
                </h1>
                <p style={{ color: 'var(--text-dim)', fontSize: 15 }}>
                  Enter a system requirement and watch the full Secure SDLC pipeline run automatically —
                  from architecture to deployment decision.
                </p>
              </div>

              {/* Input */}
              <div className="card">
                <label style={{ display: 'block', fontSize: 12, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '.06em', marginBottom: 10 }}>
                  System Requirement
                </label>
                <textarea
                  value={requirement}
                  onChange={e => setRequirement(e.target.value)}
                  placeholder="e.g. Build a secure login API with JWT authentication and rate limiting"
                  rows={4}
                  style={{
                    width: '100%', background: 'var(--surface2)',
                    border: '1px solid var(--border)', borderRadius: 'var(--radius)',
                    color: 'var(--text)', fontFamily: 'var(--sans)', fontSize: 14,
                    padding: '12px 14px', resize: 'vertical', outline: 'none',
                    lineHeight: 1.6,
                  }}
                  onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) handleRun(e) }}
                />
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 14 }}>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Ctrl+Enter to run</span>
                  <button
                    onClick={handleRun}
                    disabled={requirement.trim().length < 10}
                    style={{
                      background: requirement.trim().length >= 10 ? 'var(--accent)' : 'var(--surface2)',
                      color: requirement.trim().length >= 10 ? '#000' : 'var(--text-muted)',
                      border: 'none', borderRadius: 'var(--radius)',
                      padding: '10px 24px', fontSize: 14, fontWeight: 600,
                      cursor: requirement.trim().length >= 10 ? 'pointer' : 'not-allowed',
                      transition: 'all .15s',
                    }}
                  >
                    Run Pipeline →
                  </button>
                </div>
              </div>

              {/* Examples */}
              <div style={{ marginTop: 20 }}>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 10 }}>Try an example:</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {EXAMPLE_REQUIREMENTS.map(ex => (
                    <button key={ex} onClick={() => setRequirement(ex)} style={{
                      background: 'var(--surface)', border: '1px solid var(--border)',
                      borderRadius: 'var(--radius)', padding: '10px 14px',
                      color: 'var(--text-dim)', fontSize: 13, cursor: 'pointer',
                      textAlign: 'left', transition: 'border-color .15s',
                    }}
                    onMouseEnter={e => e.target.style.borderColor = 'var(--accent)'}
                    onMouseLeave={e => e.target.style.borderColor = 'var(--border)'}
                    >
                      {ex}
                    </button>
                  ))}
                </div>
              </div>

              {error && (
                <div style={{
                  marginTop: 16, background: 'var(--red-dim)', border: '1px solid var(--red)',
                  borderRadius: 'var(--radius)', padding: '12px 16px', color: 'var(--red)', fontSize: 13,
                }}>
                  ❌ {error}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Pipeline results view */}
        {(status === 'running' || status === 'done') && (
          <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
            {/* Sidebar */}
            <div style={{
              width: 240, flexShrink: 0, padding: '24px 16px',
              borderRight: '1px solid var(--border)', overflowY: 'auto',
            }}>
              <PipelineSidebar
                status={status}
                activeStage={activeStage}
                results={results}
                selectedStage={displayStage}
                onSelectStage={setSelectedStage}
              />
            </div>

            {/* Stage content panel */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px 28px' }}>
              {/* Stage header */}
              {displayStage && (
                <div style={{ marginBottom: 20 }}>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '.08em' }}>
                    Stage {STAGES.findIndex(s => s.key === displayStage) + 1} of {STAGES.length}
                  </div>
                  <h2 style={{ fontSize: 20, fontWeight: 700, marginTop: 4 }}>
                    {STAGES.find(s => s.key === displayStage)?.icon}{' '}
                    {STAGES.find(s => s.key === displayStage)?.label}
                  </h2>
                </div>
              )}

              {/* Running placeholder */}
              {status === 'running' && !stageData && (
                <div style={{
                  display: 'flex', flexDirection: 'column', alignItems: 'center',
                  justifyContent: 'center', height: 300, gap: 16,
                }}>
                  <PulseRing />
                  <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--mono)', fontSize: 14 }}>
                    Analysing…
                  </div>
                </div>
              )}

              {/* Stage component */}
              {StageComponent && stageData && (
                <StageComponent data={stageData} />
              )}
            </div>
          </div>
        )}
      </main>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg) } }
        @keyframes pulse { 0%,100% { transform:scale(1); opacity:.7 } 50% { transform:scale(1.3); opacity:1 } }
      `}</style>
    </div>
  )
}

function PulseRing() {
  return (
    <div style={{
      width: 48, height: 48, borderRadius: '50%',
      border: '3px solid var(--accent)',
      animation: 'pulse 1.2s ease-in-out infinite',
      boxShadow: '0 0 20px var(--accent)66',
    }} />
  )
}