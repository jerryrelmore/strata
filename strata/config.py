from pathlib import Path, PureWindowsPath
import json
from .paths import base_path, config_dir, read_config
from .metadata import normalize_field
DEFAULTS = dict(title='Strata', subtitle='Archaeological Exhibition Viewer', museum='', seconds=8, caption_size=30, caption_position='Bottom', caption_opacity=78, captions=True, transition_ms=420, shuffle=False, loop=True, reading_time=True, filename_fallback=False, autostart=False, display=0, image_dirs=['Collections'], caption_field='Auto', caption_template='', caption_line_styles='', active_playlist='', safe_margin=3, kiosk_mode='Off', kiosk_pin='', idle_seconds=120, schedule='', scheduled=False, resume=True, inhibit_sleep=True, low_performance=False)

def load(base):
    data = DEFAULTS.copy()
    try:
        raw=json.loads(read_config(base, 'settings.json').read_text(encoding='utf8'))
        if isinstance(raw,dict): data.update({k:v for k,v in raw.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
    except (OSError, ValueError): pass
    for key, lo, hi in [('seconds',1,600),('caption_size',16,72),('caption_opacity',0,100),('transition_ms',0,2000),('display',0,20),('safe_margin',0,12),('idle_seconds',10,3600)]:
        data[key]=max(lo,min(hi,data[key]))
    if data['caption_position'] not in ('Bottom','Top','Below image'): data['caption_position']='Bottom'
    data['image_dirs'] = [p.strip() for p in data['image_dirs'] if isinstance(p,str) and p.strip()]
    try: data['caption_field'] = normalize_field(data['caption_field'])
    except ValueError: data['caption_field'] = 'Auto'
    if data['caption_template']:
        from .exhibitions import template_fields
        try: template_fields(data['caption_template'])
        except ValueError: data['caption_template']=''
    from .kiosk import valid_hash, parse_schedule
    if data['kiosk_mode'] not in ('Off','Exhibition','Interactive') or not valid_hash(data['kiosk_pin']): data['kiosk_mode']='Off'
    try: parse_schedule(data['schedule'])
    except ValueError: data['scheduled']=False
    return data

def save(base, data):
    folder=config_dir(base); folder.mkdir(parents=True,exist_ok=True)
    target=folder/'settings.json'; tmp=folder/'settings.json.tmp'
    tmp.write_text(json.dumps(data, indent=2)+'\n',encoding='utf8'); tmp.replace(target)


def roots(base, data):
    result=[]
    for value in data['image_dirs']:
        p=Path(value).expanduser()
        # v0.3.2 Settings used Windows separators even for package-relative paths.
        # Preserve native absolute paths and existing POSIX filenames.
        windows=PureWindowsPath(value)
        if not p.is_absolute() and not windows.drive and not windows.root and '\\' in value and not (base/p).exists():
            p=Path(value.replace('\\','/')).expanduser()
        p=(p if p.is_absolute() else base/p).resolve()
        if p not in result: result.append(p)
    return result
