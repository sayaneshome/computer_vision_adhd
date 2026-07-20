#!/usr/bin/env bash
# NeuroGaze one-time setup (macOS / Linux).
# Installs the backend (Python venv) and the web app (npm). Run once after
# unzipping, then use ./run_dev.sh to start everything.
set -e
cd "$(dirname "$0")"

echo "▸ Checking prerequisites…"
command -v python3 >/dev/null || { echo "✗ Python 3 not found. Install Python 3.10+ from https://python.org"; exit 1; }
command -v node    >/dev/null || { echo "✗ Node.js not found. Install Node 18+ from https://nodejs.org"; exit 1; }
echo "  python: $(python3 --version)   node: $(node --version)"

echo "▸ Setting up the backend (Python venv)…"
if [ ! -d venv ]; then python3 -m venv venv; fi
# shellcheck disable=SC1091
source venv/bin/activate
python -m pip install --upgrade pip >/dev/null
pip install -r backend/requirements.txt
echo "  ✓ backend deps installed"

echo "▸ Setting up the web app (npm)…"
( cd web && npm install )
echo "  ✓ web deps installed"

cat <<'DONE'

✅ Setup complete.

Next:
  ./run_dev.sh          # starts backend (:8000) + web app (:5173)
  then open http://localhost:5173  and pick "Demo (simulated)".

Optional (mobile app):
  cd mobile && npm install && npx expo start
DONE
