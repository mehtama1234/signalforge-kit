import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

export default defineConfig({
  plugins: [react()],
  base: "./",
  build: {
    outDir: path.resolve(__dirname, "../docs/studio-app"),
    emptyOutDir: true,
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          "vendor-react": ["react", "react-dom"],
          "signal-desk-core": ["@mehtama1234/signal-desk-ui"],
          "signal-desk-charts": ["@mehtama1234/signal-desk-ui/charts"],
          "signal-desk-finance": ["@mehtama1234/signal-desk-ui/finance"],
          "signal-desk-story": ["@mehtama1234/signal-desk-ui/story"]
        }
      }
    }
  }
});
