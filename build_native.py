#!/usr/bin/env python3
"""Build on the target operating system. No cross-compilation or signing claims."""
import argparse
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from strata import VERSION, PUBLISHER, COPYRIGHT
from release_metadata import windows_version, notices

ROOT = Path(__file__).resolve().parent

def run(*args, **kw):
    subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kw)

def target():
    machine = platform.machine().lower()
    if sys.platform == 'win32' and machine in ('amd64','x86_64'):
        return 'Windows-x64'
    if sys.platform == 'darwin' and machine in ('arm64','x86_64'):
        return 'macOS-AppleSilicon' if machine=='arm64' else 'macOS-Intel'
    if sys.platform.startswith('linux') and machine in ('amd64','x86_64'):
        return 'Linux-x64'
    raise SystemExit(f'Unsupported native build target: {sys.platform} {machine}.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--smoke',action='store_true',help='Run an offscreen GUI launch/decode/icon smoke test before packaging')
    p.add_argument('--data-dir',type=Path,default=ROOT,help='Directory containing Collections, Configuration and Branding (defaults to demo source tree)')
    p.add_argument('--output',type=Path,default=ROOT/'releases')
    p.add_argument('--skip-dmg',action='store_true',help='macOS only: create ZIP but not DMG')
    args=p.parse_args(); tag=target(); source=args.data_dir.resolve(); output=args.output.resolve(); output.mkdir(parents=True,exist_ok=True)
    for name in ('Collections','Configuration','Branding'):
        if not (source/name).is_dir():raise SystemExit(f'Missing {source/name}')
    label=f'Strata-{VERSION}-{tag}'; archive=output/(label+('.tar.gz' if sys.platform.startswith('linux') else '.zip')); dmg=output/(label+'.dmg')
    if archive.exists() or (sys.platform=='darwin' and not args.skip_dmg and dmg.exists()):raise SystemExit('Output already exists; move it or choose --output before rebuilding.')
    with tempfile.TemporaryDirectory(prefix='strata-build-') as temp:
        work=Path(temp); dist=work/'dist'; stage=work/label; stage.mkdir(); name='START-EXHIBITION' if sys.platform.startswith('linux') else 'START EXHIBITION'
        cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--name',name,'--distpath',dist,'--workpath',work/'build','--specpath',work,'--collect-submodules','PIL','--exclude-module','PySide6.QtDBus','--add-data',str(ROOT/'assets'/'strata.png')+':assets','--add-data',str(ROOT/'assets'/'LICENSE.txt')+':assets']
        if sys.platform=='win32':cmd+=['--onefile','--icon',ROOT/'assets'/'strata.ico','--version-file',windows_version(work/'version.txt')]
        elif sys.platform=='darwin':cmd+=['--onedir','--icon',ROOT/'assets'/'strata.icns','--osx-bundle-identifier','org.strata.exhibitionviewer','--target-arch',platform.machine()]
        else:cmd+=['--onedir']
        run(*cmd,ROOT/'strata_launcher.py')
        if sys.platform=='win32':
            exe=stage/(name+'.exe'); shutil.copy2(dist/exe.name,exe)
        elif sys.platform=='darwin':
            bundle=stage/(name+'.app');run('ditto',dist/bundle.name,bundle);exe=bundle/'Contents'/'MacOS'/name
            info=bundle/'Contents'/'Info.plist'
            with info.open('rb') as fp: plist=plistlib.load(fp)
            plist.update(CFBundleName='Strata',CFBundleDisplayName='Strata',CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,NSHumanReadableCopyright=COPYRIGHT+' — '+PUBLISHER)
            with info.open('wb') as fp: plistlib.dump(plist,fp)
            run('codesign','--force','--sign','-','--timestamp=none',bundle)
        else:
            shutil.copytree(dist/name,stage,dirs_exist_ok=True,symlinks=True);exe=stage/name
        for folder in ('Collections','Configuration','Branding'):
            shutil.copytree(source/folder,stage/folder)
        shutil.copy2(ROOT/'MUSEUM-QUICK-START.txt',stage/'READ ME.txt')
        notices(stage)
        if sys.platform.startswith('linux'):
            shutil.copy2(ROOT/'assets'/'strata.png',stage/'strata.png')
        if args.smoke:
            # Always test with known demo data, not curated kiosk settings or a staff PIN.
            smoke_data=work/'smoke-data'; smoke_data.mkdir()
            for folder in ('Collections','Configuration','Branding'):shutil.copytree(ROOT/folder,smoke_data/folder)
            (smoke_data/'Configuration'/'settings.json').write_text('{"image_dirs":["Collections"],"kiosk_mode":"Off","autostart":false}',encoding='utf8')
            marker=work/'smoke.txt';env=os.environ.copy();env['QT_QPA_PLATFORM']='offscreen'
            run(exe,'--data-dir',smoke_data,'--smoke-test',marker,env=env,timeout=150)
            if not marker.exists() or 'icon loaded=True' not in marker.read_text(encoding='utf8'):raise RuntimeError('GUI smoke test did not produce a success marker')
            print(marker.read_text(encoding='utf8').strip())
        if sys.platform=='win32':shutil.make_archive(str(archive.with_suffix('')),'zip',work,label)
        elif sys.platform.startswith('linux'):
            shutil.make_archive(str(output/label),'gztar',work,label)
        else:
            # ditto preserves the symlinks and metadata required by Qt frameworks.
            run('ditto','-c','-k','--sequesterRsrc','--keepParent',stage,archive)
            if not args.skip_dmg:run('hdiutil','create','-volname',label,'-srcfolder',stage,'-format','UDZO',dmg)
    print(f'Build complete: {archive}')
    if dmg.exists():print(f'Disk image: {dmg}')
    print('Unsigned development distribution; validate on a clean target computer before museum deployment.')

if __name__=='__main__':main()
