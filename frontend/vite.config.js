import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Port 5173 : c'est celui que le backend FastAPI autorise (CORS)
const frontendRoot = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
  preview: { port: 4173, strictPort: true },
  build: {
    rollupOptions: {
      input: {
        main: resolve(frontendRoot, "index.html"),
        ocr: resolve(frontendRoot, "ocr.html"),
      },
    },
  },
});
