# Lancer le backend (API FastAPI)
# Utiliser Python 3.11 ou 3.12 (pas 3.14)
Set-Location $PSScriptRoot\backend
if (Test-Path venv\Scripts\Activate.ps1) {
    .\venv\Scripts\Activate.ps1
}
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
