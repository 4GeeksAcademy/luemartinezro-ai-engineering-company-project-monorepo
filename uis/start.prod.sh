#!/bin/sh
# ============================================================
# HealthCore UI — Production Startup Script
#
# Starts both Next.js applications using production server:
#   - Public Website  → http://0.0.0.0:3000
#   - Backoffice      → http://0.0.0.0:3001
# ============================================================
set -e

echo "Starting HealthCore UI services (production)..."

# Start Backoffice on port 3001 (background)
echo "Starting Backoffice on port 3001..."
cd /app/backoffice && HOSTNAME=0.0.0.0 PORT=3001 node server.js &
BACKOFFICE_PID=$!

# Start Website on port 3000 (background)
echo "Starting Public Website on port 3000..."
cd /app/website && HOSTNAME=0.0.0.0 PORT=3000 node server.js &
WEBSITE_PID=$!

# Trap SIGTERM and forward to child processes
trap 'echo "Shutting down..."; kill $BACKOFFICE_PID $WEBSITE_PID 2>/dev/null; exit 0' SIGTERM SIGINT

echo "Both services started. Waiting..."

# Wait for either process to exit
wait -n $BACKOFFICE_PID $WEBSITE_PID

# If we get here, one of the processes exited
echo "One of the UI processes exited. Stopping all..."
kill $BACKOFFICE_PID $WEBSITE_PID 2>/dev/null
exit 1
