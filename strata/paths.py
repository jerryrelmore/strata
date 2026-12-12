"""Resolve program assets separately from portable exhibition data."""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

_override = None
_config_dirs = {}

def executable_root(executable, platform):
    exe = Path(executable).resolve()
    if platform == 'darwin':
        for parent in exe.parents:
            if parent.suffix.lower() == '.app':
                return parent.parent
    return exe.parent

def default_root():
    if getattr(sys, 'frozen', False):
        return executable_root(sys.executable, sys.platform)
    return Path(__file__).resolve().parent.parent

def set_root(path):
    global _override
    _override = Path(path).expanduser().resolve()

def base_path():
    return _override if _override is not None else default_root()

def asset(name):
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
    return root / 'assets' / name

def looks_like_package(root):
    return any((root / name).is_dir() for name in ('Configuration', 'Collections', 'Branding'))

def local_data_root():
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / 'Strata'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'Strata'
    return Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / 'strata'

def config_dir(base):
    """Use the adjacent config when writable, local per-package storage otherwise."""
    base = Path(base).resolve()
    if base in _config_dirs:
        return _config_dirs[base]
    portable = base / 'Configuration'
    try:
        portable.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=portable):
            pass
        selected = portable
    except OSError:
        key = hashlib.sha256(str(base).encode('utf-8')).hexdigest()[:20]
        selected = local_data_root() / 'portable-overrides' / key
    _config_dirs[base] = selected
    return selected

def read_config(base, name):
    local = config_dir(base) / name
    portable = Path(base) / 'Configuration' / name
    return local if local.exists() else portable
