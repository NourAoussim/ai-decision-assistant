# Lance le serveur backend (API)
# Utilise le venv s'il existe, sinon le Python par défaut.
$backendDir = $PSScriptRoot
Set-Location $backendDir

$python = "$backendDir\venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
    Write-Host "Pas de venv : utilisation du Python par defaut." -ForegroundColor Yellow
    Write-Host "Pour creer le venv : py -3.12 -m venv venv puis .\venv\Scripts\Activate.ps1 puis pip install -r requirements.txt" -ForegroundColor Yellow
}

Write-Host "Demarrage du serveur sur http://127.0.0.1:8000 ..." -ForegroundColor Green
& $python -m uvicorn main:app --host 127.0.0.1 --port 8000
