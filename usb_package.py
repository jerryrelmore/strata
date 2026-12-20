"""Build the client-facing, dual-OS USB ZIP and its offline manual."""
import argparse
import base64
import hashlib
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from strata import VERSION

ROOT = Path(__file__).resolve().parent
DATA = ('Collections', 'Configuration', 'Branding')
COMMON = ('START HERE.html', 'READ ME.txt', 'LICENSE', 'COPYRIGHT.md',
          'THIRD-PARTY.md', 'PRIVACY.md', 'SECURITY.md')
NOTICES = ('Third-party licenses', 'dependency-inventory.json', 'build-requirements.lock.txt')
WINDOWS = 'START EXHIBITION.exe'
LINUX = 'START-EXHIBITION'


def write_manual(stage):
    """Single Markdown source for GitHub and a self-contained offline HTML guide."""
    import markdown
    guide = ROOT / 'docs' / 'USB-GUIDE.md'
    source = guide.read_text(encoding='utf-8')
    # Embed the actual captures, not remote URLs, so the guide survives copying.
    def embedded(match):
        alt, filename = match.groups()
        picture = guide.parent / 'screenshots' / filename
        data = base64.b64encode(picture.read_bytes()).decode('ascii')
        return f'![{alt}](data:image/png;base64,{data})'

    source, count = re.subn(r'!\[([^\]]+)\]\(screenshots/([\w-]+\.png)\)', embedded, source)
    if count < 4:
        raise ValueError('Expected the real Strata documentation screenshots')
    body = markdown.markdown(source, extensions=['fenced_code', 'tables', 'sane_lists'])
    html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Strata — USB installation &amp; visitor guide</title>
<style>
:root{color-scheme:light} *{box-sizing:border-box} body{margin:0;background:#f5f1e9;color:#242321;font:18px/1.65 system-ui,sans-serif}
main{max-width:980px;margin:auto;padding:3rem 3rem 4rem;background:#fffdf8}
h1,h2{font-family:Georgia,serif;line-height:1.25;color:#714d22} h1{font-size:2.3rem;margin:0 0 1rem} h2{font-size:1.6rem;border-top:1px solid #d6cbb8;padding-top:1.3rem;margin-top:2rem}
img{width:auto;max-width:100%;height:auto;display:block;margin:1.3rem auto;border:1px solid #c3b79e;border-radius:6px}
code{font-size:.9em;background:#efebe2;padding:2px 5px;border-radius:3px} pre{overflow:auto;background:#efebe2;padding:1rem;border-radius:6px} pre code{padding:0;background:none}
li{margin:.4rem 0} a{color:#714d22} @media(max-width:650px){main{padding:1.25rem}h1{font-size:1.8rem}} @media print{body{background:white;font-size:11pt}main{padding:0}img,pre{break-inside:avoid}h2{break-after:avoid}}
</style></head><body><main>
""" + body + '\n</main></body></html>\n'
    (Path(stage) / 'START HERE.html').write_text(html, encoding='utf-8')


def smoke_usb(exe, work):
    """Launch with no --data-dir and from unrelated CWD; require demo decode."""
    exe = Path(exe).resolve()
    work = Path(work).resolve()
    marker = work / 'usb-smoke-marker.txt'
    marker.unlink(missing_ok=True)
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
    subprocess.run([str(exe), '--smoke-test', str(marker)], cwd=work,
                   env=env, check=True, timeout=180)
    expected = 'OK: 3 photos; image decoded; icon loaded=True'
    if not marker.is_file() or expected not in marker.read_text(encoding='utf8'):
        raise RuntimeError('Relocated USB GUI smoke test did not decode the demo')
    print(f'Relocated USB smoke test: {expected}', flush=True)


def extract_package(archive, dest, label):
    dest.mkdir()
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            z.extractall(dest)
    else:
        with tarfile.open(archive, 'r:gz') as t:
            t.extractall(dest, filter='data')
    root = dest / label
    if not root.is_dir() or len(list(dest.iterdir())) != 1:
        raise ValueError(f'Expected exactly one package directory: {label}')
    return root


def contents(root):
    if not root.is_dir():
        raise ValueError(f'Missing required data folder: {root}')
    result = {}
    for p in root.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'USB data cannot contain symbolic links: {p}')
        if p.is_file():
            # Git checkout on Windows may use CRLF for JSON/text; the data is
            # semantically identical. Never normalize binary photographs.
            if p.suffix.lower() in ('.json', '.txt'):
                digest = hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            else:
                with p.open('rb') as stream:
                    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            result[p.relative_to(root).as_posix()] = digest
    return result


def assemble(windows, linux, output, smoke=False, source_archive=None):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    label = f'Strata-{VERSION}-USB-Windows-Linux-x64'
    target = output / (label + '.zip')
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(prefix='strata-usb-') as temp:
        work = Path(temp)
        win = extract_package(windows, work / 'windows', f'Strata-{VERSION}-Windows-x64')
        lin = extract_package(linux, work / 'linux', f'Strata-{VERSION}-Linux-x64')
        # No framework symlinks, platform-specific copies of collections or settings.
        for name in DATA:
            if contents(win / name) != contents(lin / name):
                raise ValueError(f'Windows and Linux package data disagree: {name}')
        stage = work / 'Strata'
        stage.mkdir()
        for name in DATA:
            shutil.copytree(lin / name, stage / name)
        for name in COMMON:
            shutil.copy2(lin / name, stage / name)
        shutil.copy2(win / WINDOWS, stage / WINDOWS)
        shutil.copy2(lin / LINUX, stage / LINUX)
        if not (stage / LINUX).stat().st_mode & 0o111:
            raise ValueError('Linux binary is not executable')
        if (lin / 'strata.png').is_file():
            shutil.copy2(lin / 'strata.png', stage / 'strata.png')
        for system, source in [('Windows-x64', win), ('Linux-x64', lin)]:
            destination = stage / 'Licenses' / system
            destination.mkdir(parents=True)
            for name in NOTICES:
                if (source / name).is_dir():
                    shutil.copytree(source / name, destination / name)
                else:
                    shutil.copy2(source / name, destination / name)
        if source_archive is not None:
            if not zipfile.is_zipfile(source_archive):
                raise ValueError('Expected a Strata source ZIP')
            (stage / 'Source').mkdir()
            shutil.copy2(source_archive, stage / 'Source' / f'Strata-{VERSION}-source.zip')
        if any(p.is_symlink() for p in stage.rglob('*')):
            raise ValueError('A shared USB ZIP must not require symbolic links')
        # ZIP preserves the ELF executable mode for Linux extractors; Windows
        # extractors/exFAT may ignore it, addressed in the included guide.
        candidate = Path(shutil.make_archive(str(work / label), 'zip', work, 'Strata'))
        if smoke:
            moved = work / 'Another USB location with spaces'
            moved.mkdir()
            with zipfile.ZipFile(candidate) as z:
                z.extractall(moved)
            relocated = moved / 'Strata' / LINUX
            relocated.chmod(0o755)  # Python zipfile does not restore UNIX modes.
            smoke_usb(relocated, work)
        shutil.move(candidate, target)
    print(f'USB bundle: {target}', flush=True)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--windows', type=Path, required=True)
    parser.add_argument('--linux', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'releases')
    parser.add_argument('--source', type=Path, help='Matching git archive of the Strata source')
    parser.add_argument('--smoke', action='store_true', help='Test combined ZIP on a Linux runner')
    args = parser.parse_args()
    assemble(args.windows, args.linux, args.output, args.smoke, args.source)


if __name__ == '__main__':
    main()
