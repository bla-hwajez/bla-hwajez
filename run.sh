#!/usr/bin/env bash
# Lance le bot Bla Hwajez : API + simulateur WhatsApp + tableau de bord, sur http://127.0.0.1:8000
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  BASE=$(command -v python3 || command -v python || true)
  if [ -z "$BASE" ]; then echo "Python introuvable : installe Python 3.10+"; exit 1; fi
  rm -rf .venv
  "$BASE" -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
fi
exec .venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 "$@"
