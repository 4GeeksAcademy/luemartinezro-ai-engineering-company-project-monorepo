# ============================================================
# HealthCore UI — Combined Dockerfile (Development)
#
# Single container for both Next.js frontends with hot reload:
#   - Public Website  → http://0.0.0.0:3000
#   - Internal Backoffice → http://0.0.0.0:3001
#
# Build context: ./uis
# ============================================================

FROM node:22-alpine

WORKDIR /app

# Install tools for healthcheck
RUN apk add --no-cache wget

# Copy dependency files for both apps (layer caching)
COPY website/package.json website/package-lock.json ./website/
COPY backoffice/package.json backoffice/package-lock.json ./backoffice/

# Install dependencies separately
RUN cd website && npm ci
RUN cd backoffice && npm ci

# Copy source code (will be overridden by bind mount in dev)
COPY website/ ./website/
COPY backoffice/ ./backoffice/

# Copy startup script
COPY start.sh /usr/local/bin/start.sh
RUN chmod +x /usr/local/bin/start.sh

EXPOSE 3000 3001

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD wget --spider http://localhost:3000/ 2>/dev/null || exit 1

CMD ["start.sh"]
