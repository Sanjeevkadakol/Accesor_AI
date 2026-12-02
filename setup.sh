#!/usr/bin/env bash
set -e

echo "=== Web Accessor Setup (Linux/macOS) ==="

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example (remember to add your GROK_API_KEY)"
fi

echo "[1/3] Setting up Python virtual environment..."
cd backend
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "[2/3] Installing Playwright Chromium browser..."
playwright install chromium

echo "[3/3] Installing Frontend dependencies..."
cd ../frontend
npm install

cd ..
echo ""
echo "Setup complete!"
echo "1. Add your GROK_API_KEY to .env"
echo "2. Start backend:  cd backend && source .venv/bin/activate && uvicorn app.main:app --reload"
echo "3. Start frontend: cd frontend && npm run dev"
