#!/bin/bash
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null; then echo 'Python 3.10 à 3.13 est nécessaire.'; exit 1; fi
python3 -c 'import sys; assert (3,10)<=sys.version_info[:2]<=(3,13), "Python 3.10 à 3.13 requis"'
if [ ! -d .venv ]; then python3 -m venv .venv; fi
if [ ! -f .venv/.installed ]; then
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
  touch .venv/.installed
fi
if ! .venv/bin/python -c 'import ctranslate2; assert ctranslate2.__version__ == "4.9.1"' >/dev/null 2>&1; then
  echo 'Installation du moteur optimisé CTranslate2…'
  if ! .venv/bin/python -m pip install --only-binary=:all: 'ctranslate2==4.9.1'; then
    echo 'Installation INT8 impossible. Retour au moteur V13 (plus lent).'
    export ECOUTE_BACKEND=pytorch
  fi
fi
exec .venv/bin/python server.py "$@"
