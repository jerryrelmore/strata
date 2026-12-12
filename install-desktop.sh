#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
python3 - <<'PY'
from pathlib import Path
import os
root=Path.cwd(); home=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local'/'share')/'applications';home.mkdir(parents=True,exist_ok=True)
# Desktop Entry Exec is not shell syntax. Quote the path and escape its reserved characters.
exec_path=str(root/'start-strata.sh').replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')
p=home/'strata-exhibition.desktop';p.write_text('[Desktop Entry]\nType=Application\nName=Strata\nComment=Archaeological Exhibition Viewer\nExec="'+exec_path+'"\nIcon='+str(root/'assets'/'strata.png')+'\nTerminal=false\nCategories=Graphics;Education;\n',encoding='utf8'); print(p)
PY
