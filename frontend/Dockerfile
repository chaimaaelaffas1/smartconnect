# =============================================================================
# SmartConnect : image du frontend (React compilé, servi par nginx)
# =============================================================================

# ---------- Étape 1 : compilation ----------
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .
# URL RELATIVE : le navigateur appelle la même origine, nginx redirige /api vers le backend
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

# ---------- Étape 2 : serveur nginx SANS privilèges (écoute sur 8080) ----------
FROM nginxinc/nginx-unprivileged:stable-alpine AS runtime
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY nginx/security-headers.conf /etc/nginx/security-headers.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
