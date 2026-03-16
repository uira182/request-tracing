import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const authTarget = process.env.VITE_AUTH_API_URL || "http://auth-api:8000";
const productsTarget = process.env.VITE_PRODUCTS_API_URL || "http://products-api:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 3000,
    proxy: {
      "/api/auth": {
        target: authTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/auth/, "")
      },
      "/api/products": {
        target: productsTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/products/, "")
      }
    }
  }
});

