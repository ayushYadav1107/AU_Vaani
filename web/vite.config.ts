import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// `npm run dev` serves the UI on :5173 and forwards API calls to the FastAPI server on :8000.
// `npm run build` writes web/dist, which FastAPI serves. The guide pages are read from ../docs/guide/*.md.
const api = "http://localhost:8000";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { "/api": api, "/openapi.json": api, "/swagger": api }, fs: { allow: [".."] } },
  build: { chunkSizeWarningLimit: 1200 },  // Mermaid is large, but only the docs pages load it
});
