import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      // Proxy API calls to the FastAPI backend
      // WHY: Avoids CORS issues in development; frontend and backend appear same-origin
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
