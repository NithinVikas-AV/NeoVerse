/**
 * moduleService.js — Module Library API Calls
 *
 * WHY THIS FILE:
 *   Fetches the module catalog from the backend and manages custom modules.
 *   The frontend's Module Library panel uses this to render available modules.
 */

import apiClient from "./apiClient.js";

export const moduleService = {
  async listBuiltin() {
    const { data } = await apiClient.get("/modules/builtin");
    return data;
  },

  async listCustom() {
    const { data } = await apiClient.get("/modules/custom");
    return data;
  },

  async createCustom(moduleConfig) {
    const { data } = await apiClient.post("/modules/custom", moduleConfig);
    return data;
  },

  async deleteCustom(moduleId) {
    await apiClient.delete(`/modules/custom/${moduleId}`);
  },
};
