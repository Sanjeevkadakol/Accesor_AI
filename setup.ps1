Write-Host "=== Web Accessor Setup (Windows) ===" -ForegroundColor Cyan

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example (remember to add your GROK_API_KEY)" -ForegroundColor Yellow
}

Write-Host "`n[1/3] Setting up Python virtual environment..." -ForegroundColor Green
Set-Location backend
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Host "`n[2/3] Installing Playwright Chromium browser..." -ForegroundColor Green
playwright install chromium

Write-Host "`n[3/3] Installing Frontend dependencies..." -ForegroundColor Green
Set-Location ..\frontend
npm install

Set-Location ..
Write-Host "`nSetup complete!" -ForegroundColor Cyan
Write-Host "1. Add your GROK_API_KEY to .env"
Write-Host "2. Start backend:  cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload"
Write-Host "3. Start frontend: cd frontend; npm run dev"
