import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Port 5173 : c'est celui que le backend FastAPI autorise (CORS)
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
