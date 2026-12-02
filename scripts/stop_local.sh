#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

for name in backend frontend; do
  if [ -f ".pids/${name}.pid" ]; then
    PID=$(cat ".pids/${name}.pid")
    if kill -0 "$PID" 2>/dev/null; then
      kill "$PID" && echo "Stopped ${name} (PID ${PID})"
    fi
    rm -f ".pids/${name}.pid"
  fi
done
