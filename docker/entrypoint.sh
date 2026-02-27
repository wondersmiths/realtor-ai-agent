#!/usr/bin/env bash
# =============================================================================
# entrypoint.sh - Lightweight process supervisor for the combined container
#
# Starts:
#   1. Python FastAPI backend on $WEB_PORT  (default 18080)
#   2. Node.js dashboard frontend on $DASHBOARD_PORT (default 3000)
#
# Both processes are run in the background; the script traps SIGTERM/SIGINT
# so that a graceful "docker stop" shuts down both services cleanly.
# =============================================================================

set -euo pipefail

WEB_PORT="${WEB_PORT:-18080}"
DASHBOARD_PORT="${DASHBOARD_PORT:-3000}"

# PIDs of child processes
BACKEND_PID=""
FRONTEND_PID=""

# Graceful shutdown handler
cleanup() {
    echo "[entrypoint] Shutting down..."
    [ -n "$BACKEND_PID" ]  && kill "$BACKEND_PID"  2>/dev/null || true
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null || true
    wait
    echo "[entrypoint] All services stopped."
    exit 0
}

trap cleanup SIGTERM SIGINT

# ---- Start the Python backend ------------------------------------------------
echo "[entrypoint] Starting backend on port ${WEB_PORT}..."
cd /app
python -m uvicorn realtor.api:app \
    --host 0.0.0.0 \
    --port "${WEB_PORT}" \
    --log-level info &
BACKEND_PID=$!

# ---- Start the Node.js frontend ---------------------------------------------
if [ -d /app/dashboard ] && [ -f /app/dashboard/package.json ]; then
    echo "[entrypoint] Starting frontend on port ${DASHBOARD_PORT}..."
    cd /app/dashboard

    # Use the production build if available, otherwise fall back to dev server
    if [ -d .next ] || [ -d dist ] || [ -d build ]; then
        npx next start -p "${DASHBOARD_PORT}" 2>/dev/null \
        || npx serve -s build -l "${DASHBOARD_PORT}" 2>/dev/null \
        || npx serve -s dist -l "${DASHBOARD_PORT}" 2>/dev/null \
        || npm start &
    else
        npm start &
    fi
    FRONTEND_PID=$!
else
    echo "[entrypoint] No dashboard found; skipping frontend."
fi

# ---- Wait for any child to exit, then exit ourselves -------------------------
echo "[entrypoint] All services running (backend=$BACKEND_PID, frontend=${FRONTEND_PID:-none})."
wait -n 2>/dev/null || wait
cleanup
