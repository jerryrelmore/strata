#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
if ! command -v python3 >/dev/null; then echo 'Install python3 first.'; exit 1; fi
python3 -m venv .venv || { echo 'Install python3-venv: sudo apt install python3-venv'; exit 1; }
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
printf '\nInstallation complete. Run ./start-strata.sh\n'
