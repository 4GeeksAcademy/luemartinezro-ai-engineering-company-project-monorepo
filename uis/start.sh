#!/bin/sh
# ============================================================
# HealthCore UI — Startup Script
#
# Starts both Next.js applications on separate ports:
#   - Public Website  → http://0.0.0.0:3000
#   - Backoffice      → http://0.0.0.0:3001
#
# Both run with hot reload in development.
# ============================================================
set -e

echo "Starting HealthCore UI services..."

# Start Backoffice on port 3001 (background)
echo "Starting Backoffice on port 3001..."
cd /app/backoffice && npm run dev -- --port 3001 --hostname 0.0.0.0 &
BACKOFFICE_PID=$!

# Start Website on port 3000 (foreground so container stays alive)
echo "Starting Public Website on port 3000..."
cd /app/website && npm run dev -- --port 3000 --hostname 0.0.0.0 &
WEBSITE_PID=$!

# Trap SIGTERM and forward to child processes
trap 'echo "Shutting down..."; kill $BACKOFFICE_PID $WEBSITE_PID 2>/dev/null; exit 0' SIGTERM SIGINT

# Wait for either process to exit
wait -n $BACKOFFICE_PID $WEBSITE_PID

# If we get here, one of the processes exited
echo "One of the UI processes exited. Stopping all..."
kill $BACKOFFICE_PID $WEBSITE_PID 2>/dev/null
exit 1
