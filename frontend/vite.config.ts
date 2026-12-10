import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Em desenvolvimento, /api vai para o backend local: o navegador vê tudo na mesma
// origem (http://localhost:5173), que é a origem que o backend aceita por padrão.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": "http://localhost:8000" },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["src/testes/setup.ts"],
  },
});
