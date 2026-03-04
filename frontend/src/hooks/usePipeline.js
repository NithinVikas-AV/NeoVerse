// src/hooks/usePipeline.js
import { useState, useCallback } from 'react'
import { secureflowApi } from '../api/secureflow'

export const STAGES = [
  { key: 'requirement', label: 'Requirement',     icon: '📋' },
  { key: 'design',      label: 'Secure Design',   icon: '🏗️' },
  { key: 'codegen',     label: 'Code Generation', icon: '💻' },
  { key: 'scanner',     label: 'Security Scan',   icon: '🔍' },
  { key: 'stride',      label: 'STRIDE',          icon: '🎯' },
  { key: 'attackpath',  label: 'Attack Paths',    icon: '⚔️' },
  { key: 'risk',        label: 'Risk Scoring',    icon: '📊' },
  { key: 'gate',        label: 'Deploy Gate',     icon: '🚦' },
]

export function usePipeline() {
  const [status,     setStatus]     = useState('idle')   // idle | running | done | error
  const [results,    setResults]    = useState(null)
  const [error,      setError]      = useState(null)
  const [activeStage,setActiveStage]= useState(null)

  const run = useCallback(async (requirement) => {
    setStatus('running')
    setResults(null)
    setError(null)
    setActiveStage(STAGES[0].key)

    try {
      // Simulate stage-by-stage progress while waiting for full response
      let stageIdx = 0
      const ticker = setInterval(() => {
        stageIdx = Math.min(stageIdx + 1, STAGES.length - 1)
        setActiveStage(STAGES[stageIdx].key)
      }, 600)

      const data = await secureflowApi.runPipeline(requirement)

      clearInterval(ticker)
      setResults(data)
      setActiveStage('gate')
      setStatus('done')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }, [])

  const reset = useCallback(() => {
    setStatus('idle')
    setResults(null)
    setError(null)
    setActiveStage(null)
  }, [])

  return { status, results, error, activeStage, run, reset }
}