#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "Starting Clinical Assist AI (Offline-ready local stack)..."
mkdir -p .pids

if [ -f ".venv/bin/activate" ]; then
  source .venv/bin/activate
fi

export OFFLINE_MODE="${OFFLINE_MODE:-true}"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

uvicorn backend.main:app --host 127.0.0.1 --port 8000 > .pids/backend.log 2>&1 &
echo $! > .pids/backend.pid
echo "Backend started on http://127.0.0.1:8000 (PID $(cat .pids/backend.pid))"

cd frontend
npm run dev -- --host 127.0.0.1 --port 5173 > ../.pids/frontend.log 2>&1 &
echo $! > ../.pids/frontend.pid
echo "Frontend started on http://127.0.0.1:5173 (PID $(cat ../.pids/frontend.pid))"
