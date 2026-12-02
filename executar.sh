#!/usr/bin/env bash
# Cria o ambiente virtual na primeira execução e abre o app.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
.venv/bin/pip install -q -r requirements.txt
.venv/bin/streamlit run app.py
