#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
[[ -x .venv/bin/python ]] || ./install.sh
.venv/bin/python -m pip install 'pyinstaller>=6.12,<7'
.venv/bin/python -m PyInstaller --noconfirm --clean --onefile --windowed --name START-EXHIBITION --collect-submodules PIL --add-data assets/strata.png:assets strata_launcher.py
mkdir -p portable
cp dist/START-EXHIBITION portable/
cp -r Configuration Branding Collections portable/
cp MUSEUM-QUICK-START.txt portable/
echo 'Portable folder ready: portable/ (test on each target Ubuntu version).'
