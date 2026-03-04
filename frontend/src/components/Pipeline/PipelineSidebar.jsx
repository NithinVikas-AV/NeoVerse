// src/components/Pipeline/PipelineSidebar.jsx
import { STAGES } from '../../hooks/usePipeline'

export function PipelineSidebar({ status, activeStage, results, onSelectStage, selectedStage }) {
  const getStageStatus = (key) => {
    if (!results) {
      if (status === 'running') {
        const idx = STAGES.findIndex(s => s.key === key)
        const activeIdx = STAGES.findIndex(s => s.key === activeStage)
        if (idx < activeIdx) return 'done'
        if (idx === activeIdx) return 'running'
        return 'pending'
      }
      return 'pending'
    }
    return results.stages[key] ? 'done' : 'pending'
  }

  return (
    <div style={{
      width: 220, flexShrink: 0,
      display: 'flex', flexDirection: 'column', gap: 4,
    }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '.08em', marginBottom: 8, paddingLeft: 4 }}>
        Pipeline Stages
      </div>
      {STAGES.map((stage, i) => {
        const stageStatus = getStageStatus(stage.key)
        const isSelected = selectedStage === stage.key
        const isDone = stageStatus === 'done'
        const isRunning = stageStatus === 'running'

        return (
          <button
            key={stage.key}
            onClick={() => isDone && onSelectStage(stage.key)}
            style={{
              display: 'flex', alignItems: 'center', gap: 10,
              padding: '10px 12px', borderRadius: 'var(--radius)',
              background: isSelected ? 'var(--accent-dim)' : isRunning ? 'var(--surface2)' : 'transparent',
              border: isSelected ? '1px solid var(--accent)' : isRunning ? '1px solid var(--accent)44' : '1px solid transparent',
              cursor: isDone ? 'pointer' : 'default',
              textAlign: 'left', width: '100%', transition: 'all .15s',
              opacity: !isDone && !isRunning ? 0.45 : 1,
            }}
          >
            {/* Step indicator */}
            <div style={{
              width: 26, height: 26, borderRadius: '50%', flexShrink: 0,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: isDone ? 'var(--green-dim)' : isRunning ? 'var(--accent-dim)' : 'var(--surface2)',
              border: `1px solid ${isDone ? 'var(--green)' : isRunning ? 'var(--accent)' : 'var(--border)'}`,
              fontSize: isDone ? 12 : 11,
              color: isDone ? 'var(--green)' : isRunning ? 'var(--accent)' : 'var(--text-muted)',
            }}>
              {isRunning ? <Spinner /> : isDone ? '✓' : i + 1}
            </div>

            <div>
              <div style={{
                fontSize: 13, fontWeight: isSelected ? 600 : 500,
                color: isSelected ? 'var(--accent)' : isDone ? 'var(--text)' : 'var(--text-muted)',
              }}>
                {stage.icon} {stage.label}
              </div>
            </div>
          </button>
        )
      })}

      {/* Duration */}
      {results && (
        <div style={{ marginTop: 12, padding: '10px 12px', borderTop: '1px solid var(--border)' }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Pipeline completed in</div>
          <div style={{ fontFamily: 'var(--mono)', fontSize: 15, color: 'var(--green)', fontWeight: 600 }}>
            {results.duration_s}s
          </div>
        </div>
      )}
    </div>
  )
}

function Spinner() {
  return (
    <div style={{
      width: 10, height: 10, border: '2px solid var(--accent)44',
      borderTop: '2px solid var(--accent)', borderRadius: '50%',
      animation: 'spin 0.7s linear infinite',
    }} />
  )
}