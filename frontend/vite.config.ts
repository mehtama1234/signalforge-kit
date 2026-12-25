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
          "house-core": ["house-ui"],
          "house-charts": ["house-ui/charts"],
          "house-finance": ["house-ui/finance"],
          "house-story": ["house-ui/story"]
        }
      }
    }
  }
});
