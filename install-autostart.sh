#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
[[ -x .venv/bin/python ]] || { echo 'Run ./install.sh first'; exit 1; }
python3 - "$PWD/run-exhibition.sh" <<'PY'
import os,sys
from pathlib import Path
p=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'autostart'/'strata-exhibition.desktop'
p.parent.mkdir(parents=True,exist_ok=True)
# Escape Desktop Entry Exec metacharacters (not a shell command).
cmd=sys.argv[1].replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')
p.write_text('[Desktop Entry]\nType=Application\nName=Strata Exhibition\nExec="'+cmd+'"\nTerminal=false\nX-GNOME-Autostart-enabled=true\n',encoding='utf8')
print('Installed login autostart:',p)
print('Remove that file to disable it. Automatic OS login is not configured.')
PY
