import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// API_TARGET lets testers point the dev server at a disposable backend (e.g. http://127.0.0.1:8012)
// without touching the demo backend on :8000.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": process.env.API_TARGET || "http://localhost:8000" } },
});
