"""Generate PE resource, dependency records, and package notices."""
import importlib.metadata as md
import json
import platform
import shutil
import sys
from pathlib import Path
from strata import VERSION, PUBLISHER, COPYRIGHT, LICENSE_ID, SOURCE_URL

ROOT=Path(__file__).resolve().parent

def windows_version(path):
    version=tuple(map(int,VERSION.split('.')))+(0,)
    strings={'CompanyName':PUBLISHER,'FileDescription':'Strata — Archaeological Exhibition Viewer','FileVersion':VERSION+'.0','InternalName':'Strata','LegalCopyright':COPYRIGHT,'OriginalFilename':'START EXHIBITION.exe','ProductName':'Strata','ProductVersion':VERSION}
    entries=',\n'.join(f'StringStruct({k!r}, {v!r})' for k,v in strings.items())
    path.write_text(f'''# UTF-8
VSVersionInfo(ffi=FixedFileInfo(filevers={version}, prodvers={version}, mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)), kids=[StringFileInfo([StringTable('040904B0', [{entries}])]), VarFileInfo([VarStruct('Translation', [1033,1200])])])
''',encoding='utf8')
    return path

def notices(stage):
    for filename in ('LICENSE','COPYRIGHT.md','THIRD-PARTY.md','PRIVACY.md','SECURITY.md'):
        shutil.copy2(ROOT/filename,stage/filename)
    licenses=stage/'Third-party licenses';licenses.mkdir()
    for name in ('GPL-3.0.txt','LGPL-3.0.txt'):
        shutil.copy2(ROOT/'licenses'/name,licenses/name)
    inventory=[]
    for dist in sorted(md.distributions(),key=lambda d:(d.metadata.get('Name') or '').lower()):
        name=dist.metadata.get('Name','unknown'); version=dist.version
        inventory.append({'name':name,'version':version,'license':dist.metadata.get('License-Expression') or dist.metadata.get('License'),'purl':f'pkg:pypi/{name.lower()}@{version}'})
        for f in dist.files or []:
            normalized=str(f).replace(chr(92),'/')
            if '.dist-info/' in normalized and (any(word in f.name.lower() for word in ('license','copying','notice','copyright')) or 'licenses' in f.parts):
                src=Path(dist.locate_file(f)); dest=licenses/name/normalized.split('.dist-info/',1)[-1];dest.parent.mkdir(parents=True,exist_ok=True)
                if src.is_file():shutil.copy2(src,dest)
    runtime=Path(sys.base_prefix)/'LICENSE.txt'
    if not runtime.is_file():
        runtime=Path(sys.base_prefix)/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'LICENSE.txt'
    if runtime.is_file():shutil.copy2(runtime,licenses/'Python-LICENSE.txt')
    (stage/'dependency-inventory.json').write_text(json.dumps({'application':'Strata','version':VERSION,'license':LICENSE_ID,'source':SOURCE_URL,'python':platform.python_version(),'platform':platform.platform(),'scope':'Build environment Python distribution inventory; not exhaustive binary SBOM','packages':inventory},indent=2),encoding='utf8')
    (stage/'build-requirements.lock.txt').write_text('\n'.join(f"{p['name']}=={p['version']}" for p in inventory)+'\n',encoding='utf8')
