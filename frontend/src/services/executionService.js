/**
 * executionService.js — Execution API Calls + SSE Streaming
 *
 * WHY THIS FILE:
 *   Handles workflow run triggering and real-time log streaming.
 *   The streamLogs() method uses the EventSource API (SSE) to receive
 *   live log events from the backend without polling.
 *
 *   WHY SSE over WebSockets for logs:
 *   - SSE is unidirectional (server → client) — all we need for log streaming
 *   - Native browser support, no library needed
 *   - Auto-reconnects if connection drops
 *   - Works over standard HTTP/2
 */

import apiClient from "./apiClient.js";

export const executionService = {
  /**
   * Start a workflow run.
   * Returns immediately with the run record (execution happens in background).
   */
  async startRun(workflowId, projectInput) {
    const { data } = await apiClient.post(`/executions/${workflowId}/run`, {
      project_input: projectInput,
    });
    return data;
  },

  async getRun(runId) {
    const { data } = await apiClient.get(`/executions/${runId}`);
    return data;
  },

  async listRuns(workflowId) {
    const { data } = await apiClient.get(`/executions/workflow/${workflowId}`);
    return data;
  },

  /**
   * Stream live log events via Server-Sent Events.
   *
   * @param {number} runId - The run to stream logs for
   * @param {function} onLog - Called with each log entry {type, msg, module_id}
   * @param {function} onComplete - Called when stream ends
   * @returns {EventSource} - Call .close() to stop streaming
   */
  streamLogs(runId, onLog, onComplete) {
    const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";
    const es = new EventSource(`${baseUrl}/executions/${runId}/stream`);

    es.onmessage = (event) => {
      const entry = JSON.parse(event.data);
      if (entry.type === "done") {
        es.close();
        onComplete?.();
      } else {
        onLog?.(entry);
      }
    };

    es.onerror = () => {
      es.close();
      onComplete?.();
    };

    return es;
  },

  async cancelRun(runId) {
    await apiClient.post(`/executions/${runId}/cancel`);
  },
};
