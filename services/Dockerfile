# ============================================================
# HealthCore Backend API — Dockerfile (Development)
#
# Build context: repository root (.)
# Dockerfile: ./services/Dockerfile
#
# Uses uv for dependency management.
# Starts Uvicorn with --reload for hot reload in development.
# ============================================================

FROM python:3.14-alpine

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /bin/

# Install tools for healthcheck
RUN apk add --no-cache wget

WORKDIR /app

# ── Dependencies ────────────────────────────────────────────
COPY services/api/requirements.txt ./requirements.txt

RUN uv pip install --system -r requirements.txt

# ── Shared packages (healthcore validation, types) ─────────
# The app/__init__.py expects packages/shared to be on sys.path.
# We place it at /shared-packages and set PYTHONPATH so the
# import healthcore works both from the API and scripts.
COPY packages/shared/ /shared-packages/

ENV PYTHONPATH=/shared-packages:$PYTHONPATH

# ── Application code ───────────────────────────────────────
COPY services/api/ .

# ── Data directory for TinyDB ──────────────────────────────
RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --spider http://localhost:8000/health 2>/dev/null || exit 1

CMD ["uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]
