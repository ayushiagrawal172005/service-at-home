import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  server: {
    // The API runs separately during development; the browser sees one origin.
    // End-to-end tests (`--mode e2e`) use their own API, so they never touch your data.
    proxy: {
      "/api":
        mode === "e2e" ? "http://127.0.0.1:8010" : "http://127.0.0.1:8000",
    },
  },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"], // e2e/ holds the browser journeys, run by Playwright
    setupFiles: ["src/test/setup.ts"],
  },
}));
