# Lance le bot Bla Hwajez : API + simulateur WhatsApp + tableau de bord, sur http://127.0.0.1:8000
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    # Python de base : le lanceur « py » d'abord (installé avec Python sur Windows), sinon « python »
    $avecPy = [bool](Get-Command py -ErrorAction SilentlyContinue)
    $avecPython = [bool](Get-Command python -ErrorAction SilentlyContinue)
    if (-not $avecPy -and -not $avecPython) {
        Write-Host "Python introuvable. Installe Python 3.10+ depuis https://www.python.org/downloads/ puis relance .\run.ps1" -ForegroundColor Red
        exit 1
    }

    # Un .venv cassé (essai précédent raté) est recréé
    if (Test-Path .venv) { Remove-Item -Recurse -Force .venv }

    Write-Host "Création de l'environnement .venv ..."
    if ($avecPy) { & py -3 -m venv .venv } else { & python -m venv .venv }
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPython)) {
        Write-Host "Impossible de créer .venv" -ForegroundColor Red
        exit 1
    }

    Write-Host "Installation des dépendances (une seule fois) ..."
    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "L'installation des dépendances a échoué. Supprime .venv et relance .\run.ps1" -ForegroundColor Red
        exit 1
    }
}

& $venvPython -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 @args
