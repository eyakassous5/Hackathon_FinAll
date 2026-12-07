import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const frontendRoot = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [react()],
  cacheDir: process.env.VITE_RIZ9I_DB_MODE === "local_v2" ? "node_modules/.vite-v2" : undefined,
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
