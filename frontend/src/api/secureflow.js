// src/api/secureflow.js
// ─────────────────────────────────────────────────────────────────────────────
// Single module for all HTTP communication with the FastAPI backend.
// Swap BASE_URL or add auth headers here — no component changes needed.
// ─────────────────────────────────────────────────────────────────────────────

const BASE_URL = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const secureflowApi = {
  /** Run the complete pipeline for a requirement string */
  runPipeline: (requirement) =>
    request('/pipeline/run', {
      method: 'POST',
      body: JSON.stringify({ requirement }),
    }),

  /** Re-run a single stage by name */
  runStage: (stageName, requirement) =>
    request(`/pipeline/stage/${stageName}`, {
      method: 'POST',
      body: JSON.stringify({ requirement }),
    }),

  /** Health check */
  health: () => request('/health', { method: 'GET' }),
}