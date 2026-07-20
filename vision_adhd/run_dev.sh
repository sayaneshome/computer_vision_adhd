#!/usr/bin/env bash
# NeuroGaze dev launcher — starts the FastAPI backend and the Vite web app together.
# Usage: ./run_dev.sh   (Ctrl-C stops both)
set -e
cd "$(dirname "$0")"

# --- backend ---
if [ ! -d venv ]; then
  echo "Creating venv…"
  python3 -m venv venv
fi
source venv/bin/activate
pip install -q -r backend/requirements.txt

echo "Starting backend on http://localhost:8000 …"
uvicorn backend.main:app --port 8000 --reload &
BACK_PID=$!

# --- web ---
cd web
if [ ! -d node_modules ]; then
  echo "Installing web deps…"
  npm install
fi
echo "Starting web app on http://localhost:5173 …"
npm run dev &
WEB_PID=$!

trap "echo; echo 'Stopping…'; kill $BACK_PID $WEB_PID 2>/dev/null" EXIT
wait
