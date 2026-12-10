import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  // Origine de l'API, déduite de VITE_API_BASE_URL.
  // Accepte une URL absolue (http://localhost:8000/api/v1) OU relative (/api/v1, même origine via nginx).
  const apiOrigin = new URL(
    env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
    "http://localhost",
  ).origin;

  const contentSecurityPolicy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    `connect-src 'self' ${apiOrigin}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");

  const securityHeaders = {
    "Content-Security-Policy": contentSecurityPolicy,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=(), payment=()",
  };

  return {
    plugins: [react()],
    // En-têtes appliqués à la version COMPILÉE servie par « npm run preview » (pas au serveur de développement)
    preview: { headers: securityHeaders },
  };
});