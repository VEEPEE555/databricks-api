#!/bin/bash
# Starts both services in the one container: FastAPI backend (port 8000) and
# Streamlit UI (port 8501). They're independent processes sharing this
# container, not supervised by anything fancier - if either one exits, this
# script brings the whole container down so Kubernetes/OpenShift restarts
# the pod, rather than silently limping along with only one service up.
set -e

uvicorn app.backend.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

streamlit run app/frontend/Home_Page.py \
    --server.address=0.0.0.0 --server.port=8501 \
    --server.headless=true --browser.gatherUsageStats=false &
FRONTEND_PID=$!

# Terminates both children, escalating to SIGKILL after a short grace period
# for any that don't exit on SIGTERM.
terminate_children() {
    kill -TERM "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
    for _ in $(seq 1 10); do
        kill -0 "$BACKEND_PID" 2>/dev/null || kill -0 "$FRONTEND_PID" 2>/dev/null || return
        sleep 1
    done
    kill -KILL "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

trap 'terminate_children; exit 0' TERM INT

# Block until either process exits, then tear down the other and propagate
# the exit code.
wait -n "$BACKEND_PID" "$FRONTEND_PID"
EXIT_CODE=$?
terminate_children
exit "$EXIT_CODE"
