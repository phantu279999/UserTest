#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --upgrade -r requirements-all.txt -r requirements-smart.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python -m patchright install chromium
touch .venv/usertest-ready-v15
printf 'Setup complete. Run: .venv/bin/python start.py\n'
