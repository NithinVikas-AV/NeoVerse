/**
 * apiClient.js — Axios HTTP Client
 *
 * WHY THIS FILE:
 *   Centralizes API configuration. All services import this client.
 *   Benefits:
 *   - Base URL configured once (changes between dev/prod in one place)
 *   - Global error handling (401 → redirect to login, etc.)
 *   - Request/response interceptors for auth headers, logging
 *   - Consistent timeout across all API calls
 */

import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1",
  timeout: 30000,  // 30s — LLM calls can be slow
  headers: {
    "Content-Type": "application/json",
  },
});

// Response interceptor: handle common errors globally
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 422) {
      // Pydantic validation error — extract field errors
      const detail = error.response.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((e) => `${e.loc.join(".")}: ${e.msg}`).join(", ")
        : detail;
      return Promise.reject(new Error(msg || "Validation error"));
    }
    return Promise.reject(error);
  }
);

export default apiClient;
