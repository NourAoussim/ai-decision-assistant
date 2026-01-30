# Lancer le frontend (React + Vite)
Set-Location $PSScriptRoot\frontend
if (-not (Test-Path node_modules)) { npm install }
npm run dev
