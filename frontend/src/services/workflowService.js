/**
 * workflowService.js — Workflow API Calls
 *
 * WHY THIS FILE:
 *   Encapsulates all API calls related to workflow CRUD.
 *   Components import from this service, not from apiClient directly.
 *
 *   Benefits:
 *   - If the API changes, only this file needs updating
 *   - Easy to mock in tests
 *   - Business logic (data transformation) separated from UI
 */

import apiClient from "./apiClient.js";

export const workflowService = {
  async list() {
    const { data } = await apiClient.get("/workflows/");
    return data;
  },

  async get(id) {
    const { data } = await apiClient.get(`/workflows/${id}`);
    return data;
  },

  async create(workflow) {
    const { data } = await apiClient.post("/workflows/", workflow);
    return data;
  },

  async update(id, updates) {
    const { data } = await apiClient.put(`/workflows/${id}`, updates);
    return data;
  },

  async delete(id) {
    await apiClient.delete(`/workflows/${id}`);
  },

  async exportWorkflow(id) {
    const { data } = await apiClient.get(`/workflows/${id}/export`);
    return data;
  },
};
