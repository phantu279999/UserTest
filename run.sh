#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -f .venv/usertest-ready-v15 ]; then sh setup.sh; fi
exec .venv/bin/python start.py
