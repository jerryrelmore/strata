"""Portable, non-destructive exhibition data and collection auditing."""
from pathlib import Path
from dataclasses import replace
import json, re, uuid, warnings
from PIL import Image, ExifTags
from .catalog import Entry, description, render_image, read_exif
from .metadata import CAPTION_CHOICES, normalize_field
from .paths import config_dir, read_config

TOKEN = re.compile(r'\{([^{}]+)\}')

def template_fields(template):
    return {name: normalize_field(name) for name in TOKEN.findall(template)}

def template_caption(im, template):
    fields = template_fields(template)
    values = {name: description(im, field)[0] for name, field in fields.items()}
    lines = []
    for line in template.splitlines():
        keys = TOKEN.findall(line)
        if keys and not any(values[k] for k in keys): continue
        lines.append(TOKEN.sub(lambda m: values[m.group(1)], line))
    return '\n'.join(lines).strip()

def path_ref(base, path):
    p = Path(path).resolve()
    try: return p.relative_to(Path(base).resolve()).as_posix()
    except ValueError: return str(p)

def resolve_ref(base, ref):
    p = Path(ref).expanduser()
    return (p if p.is_absolute() else Path(base)/p).resolve()

def duration(value):
    return max(0, min(600, value)) if type(value) is int else 0

def sanitize(data):
    if not isinstance(data, dict): raise ValueError('Exhibition data must be an object')
    out = {'playlists': {}, 'favorites': []}
    playlists = data.get('playlists', {})
    if not isinstance(playlists, dict): raise ValueError('Invalid playlists')
    for name, items in playlists.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(items, list): continue
        result=[]
        for item in items:
            if not isinstance(item, dict): continue
            kind=item.get('kind')
            if kind=='photo' and isinstance(item.get('path'),str) and item['path'].strip():
                result.append(dict(kind=kind,path=item['path'],seconds=duration(item.get('seconds'))))
            elif kind=='title' and isinstance(item.get('title'),str):
                result.append(dict(kind=kind,title=item['title'][:1000],body=str(item.get('body',''))[:10000],seconds=duration(item.get('seconds')),id=item['id'] if isinstance(item.get('id'),str) and re.fullmatch(r'[a-f0-9]{32}',item['id']) else uuid.uuid4().hex))
        out['playlists'][name.strip()]=result
    fav=data.get('favorites',[])
    if isinstance(fav,list): out['favorites']=list(dict.fromkeys(x for x in fav if isinstance(x,str) and x.strip()))
    return out

def read(base):
    try: return sanitize(json.loads(read_config(base, 'exhibitions.json').read_text(encoding='utf8')))
    except (OSError,ValueError): return {'playlists':{},'favorites':[]}

def write(base,data):
    p=config_dir(base)/'exhibitions.json'; p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); tmp.replace(p)

def playlist_entries(base, entries, items):
    by_path={e.path.resolve():e for e in entries}; result=[]; missing=[]
    for item in items:
        if item['kind']=='title':
            result.append(Entry(base/'Configuration'/('.title-'+item['id']), 'Title slide', item['body'], 'Exhibition title', '', item['seconds'], item['title']))
        else:
            p=resolve_ref(base,item['path']); e=by_path.get(p)
            if e: result.append(replace(e,seconds=item['seconds']))
            else: missing.append(item['path'])
    return result,missing

def audit(entries, progress=None, verify_pixels=False):
    counts={}; bad=[]; missing=[]; total=len(entries)
    for i,e in enumerate(entries):
        if not e.caption: missing.append(str(e.path))
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error',Image.DecompressionBombWarning)
                with Image.open(e.path) as im:
                    tags=set(im.getexif())
                    try: tags.update(im.getexif().get_ifd(34665))
                    except Exception: pass
                    if hasattr(im,'tag_v2'): tags.update(im.tag_v2)
                    fields={v for _,v in CAPTION_CHOICES if v!='Auto'}
                    fields.update(ExifTags.TAGS.get(t,str(t)) for t in tags if t not in (34665,34853,37500,40965))
                    for f in sorted(fields):
                        try: value=description(im,f)[0]
                        except (ValueError,TypeError): continue
                        if value:
                            row=counts.setdefault(f,{'count':0,'samples':[]}); row['count']+=1
                            sample=value[:250]
                            if sample not in row['samples'] and len(row['samples'])<3: row['samples'].append(sample)
                if verify_pixels: render_image(e.path,256)
        except Exception as exc: bad.append((str(e.path),str(exc)))
        if progress and (i%25==0 or i+1==total):progress(i+1,total)
    return {'total':total,'fields':counts,'missing_captions':missing,'unreadable':bad,'pixel_validation':verify_pixels}
