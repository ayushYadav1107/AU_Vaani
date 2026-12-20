#!/usr/bin/env bash
# AU Vaani: start on macOS / Linux. Needs Python 3.10+.
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
[ -f data/customers.json ] || python data/generate_synthetic.py
[ -f web/dist/index.html ] || (cd web && npm ci && npm run build)  # needs Node.js 22+
echo "Home page:       http://localhost:8000"
echo "Audit dashboard: http://localhost:8000/dashboard"
python -m uvicorn backend.main:app --port 8000
