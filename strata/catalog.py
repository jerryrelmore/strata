"""Read-only collection discovery and metadata extraction, independent of Qt."""
from dataclasses import dataclass
from pathlib import Path
import re, sqlite3, hashlib, warnings, io
from PIL import Image, ImageOps, ImageCms, IptcImagePlugin
import xml.etree.ElementTree as ET
from PIL import ExifTags
from .metadata import exif_tag, normalize_field

EXTENSIONS = {'.jpg', '.jpeg', '.tif', '.tiff', '.png'}
Image.MAX_IMAGE_PIXELS = 180_000_000

@dataclass(frozen=True)
class Entry:
    path: Path
    collection: str
    caption: str
    source: str = ''
    error: str = ''
    seconds: int = 0
    title: str = ''


def clean(value):
    if isinstance(value, (tuple, list)):
        return '\n'.join(filter(None, (clean(v) for v in value)))
    if isinstance(value, bytes):
        for encoding in ('utf-8', 'cp1252', 'latin-1'):
            try:
                value = value.decode(encoding)
                break
            except UnicodeDecodeError:
                pass
    if not isinstance(value, str):
        return ''
    return ''.join(c for c in value if c in '\n\t' or c.isprintable()).strip()


def xmp_description(im):
    raw = im.info.get('xmp') or im.info.get('XML:com.adobe.xmp')
    if not raw and hasattr(im, 'tag_v2'):
        raw = im.tag_v2.get(700)
    if not raw:
        return ''
    try:
        root = ET.fromstring(raw)
        desc = root.find('.//{http://purl.org/dc/elements/1.1/}description')
        if desc is None:
            return ''
        for node in desc.iter('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}li'):
            if node.get('{http://www.w3.org/XML/1998/namespace}lang') == 'x-default':
                return clean(node.text)
        return clean(' '.join(desc.itertext()))
    except (ET.ParseError, TypeError, ValueError):
        return ''


def exif_text(value, tag, endian=None):
    if value is None:
        return ''
    if tag in (40091, 40092, 40093, 40094, 40095, 37510):
        if isinstance(value, (tuple, list)) and all(isinstance(n, int) and 0 <= n <= 255 for n in value):
            value = bytes(value)
        if isinstance(value, bytes):
            try:
                if tag != 37510:
                    return clean(value.decode('utf-16-le'))
                prefix, payload = value[:8], value[8:]
                if prefix == b'ASCII\x00\x00\x00':
                    return clean(payload)
                if prefix == b'UNICODE\x00':
                    if payload.startswith((b'\xff\xfe', b'\xfe\xff')):
                        return clean(payload.decode('utf-16'))
                    return clean(payload.decode('utf-16-le' if endian == '<' else 'utf-16-be'))
                if prefix == b'JIS\x00\x00\x00\x00\x00':
                    return clean(payload.decode('shift_jis'))
                if prefix == b'\x00'*8:
                    return clean(payload)
            except UnicodeError:
                return ''
    if isinstance(value, (int, float)):
        return str(value)
    return clean(value)


def read_exif(im, tag):
    try:
        ex = im.getexif()
        value = exif_text(ex.get(tag), tag, getattr(ex, 'endian', None))
        if value:
            return value
        # UserComment, DateTimeOriginal and many camera fields are in ExifIFD.
        value = exif_text(ex.get_ifd(34665).get(tag), tag, getattr(ex, 'endian', None))
        if value:
            return value
    except Exception:
        pass
    if hasattr(im, 'tag_v2'):
        try:
            return exif_text(im.tag_v2.get(tag), tag, getattr(im.tag_v2, '_endian', None))
        except Exception:
            pass
    return ''


def description(im, caption_field='Auto'):
    field = normalize_field(caption_field)
    if field == 'Auto':
        for candidate in ('ImageDescription', 'PNG Description', 'IPTC Caption', 'XMP Description'):
            value, source = description(im, candidate)
            if value:
                return value, source
        return '', ''
    if field == 'PNG Description':
        if im.format == 'PNG':
            for key, val in im.info.items():
                if key.lower() in ('description', 'imagedescription') and clean(val):
                    return clean(val), field
    elif field == 'IPTC Caption':
        try:
            value = clean((IptcImagePlugin.getiptcinfo(im) or {}).get((2, 120)))
            if value:
                return value, field
        except Exception:
            pass
    elif field == 'XMP Description':
        value = xmp_description(im)
        if value:
            return value, field
    else:
        tag = exif_tag(field)
        value = read_exif(im, tag)
        if value:
            return value, 'EXIF ' + ExifTags.TAGS.get(tag, f'0x{tag:04X}')
    return '', ''


def natural_key(s):
    return tuple((1, int(x)) if x.isdigit() else (0, x.casefold()) for x in re.split(r'(\d+)', str(s)))


def discover(root, cache_dir=None, progress=None, caption_field='Auto', template=''):
    caption_field = normalize_field(caption_field)
    root = Path(root).resolve()
    paths = sorted((p for p in root.rglob('*') if p.suffix.lower() in EXTENSIONS and p.is_file() and not p.is_symlink()), key=lambda p: natural_key(p.relative_to(root))) if root.is_dir() else []
    conn = None
    if cache_dir is not None:
        try:
            cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(cache_dir / (hashlib.sha256(('caption-v2\0' + str(root) + '\0' + caption_field + '\0' + template).encode()).hexdigest()[:24] + '.sqlite3'))
            conn.execute('CREATE TABLE IF NOT EXISTS images (path TEXT PRIMARY KEY, size INTEGER, mtime INTEGER, caption TEXT, source TEXT, error TEXT)')
        except (OSError, sqlite3.Error):
            if conn: conn.close()
            conn = None
    result = []
    try:
        for i, p in enumerate(paths):
            rel = p.relative_to(root); name = str(rel)
            collection = rel.parts[0] if len(rel.parts) > 1 else 'Unsorted photographs'
            caption = source = error = ''
            try:
                stat = p.stat()
                row = conn.execute('SELECT caption, source, error FROM images WHERE path=? AND size=? AND mtime=?', (name, stat.st_size, stat.st_mtime_ns)).fetchone() if conn else None
                if row and not row[2]:
                    caption, source, error = row
                else:
                    with warnings.catch_warnings():
                        warnings.simplefilter('error', Image.DecompressionBombWarning)
                        with Image.open(p) as im:
                            if template:
                                from .exhibitions import template_caption
                                caption, source = template_caption(im, template), 'Caption template'
                            else:
                                caption, source = description(im, caption_field)
                    if conn:
                        conn.execute('INSERT OR REPLACE INTO images VALUES (?,?,?,?,?,?)', (name, stat.st_size, stat.st_mtime_ns, caption, source, error))
            except Exception as exc:
                error = str(exc)
            result.append(Entry(p, collection, caption, source, error))
            if progress and (i % 50 == 0 or i == len(paths)-1):
                progress(i+1, len(paths))
        if conn: conn.commit()
    finally:
        if conn: conn.close()
    return result


def render_image(path, max_edge=4096):
    """Decode one image, preserve aspect ratio, respect orientation, convert ICC to sRGB."""
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(path) as src:
            if src.format == 'JPEG':
                src.draft('RGB', (max_edge, max_edge))
            im = ImageOps.exif_transpose(src)
            # Downsample before converting high-bit-depth/large TIFFs to RGB.
            try:
                im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
            except ValueError:
                im = im.convert('RGB'); im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
            icc = im.info.get('icc_profile')
            if icc:
                try:
                    im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), outputMode='RGBA' if 'A' in im.getbands() else 'RGB')
                except (OSError, ValueError, ImageCms.PyCMSError):
                    pass
            if 'A' in im.getbands() or 'transparency' in im.info:
                rgba = im.convert('RGBA'); bg = Image.new('RGB', rgba.size, (15,15,15)); bg.paste(rgba, mask=rgba.getchannel('A')); im = bg
            return im.convert('RGB')


def discover_roots(roots, cache_dir=None, progress=None, caption_field='Auto', template=''):
    from dataclasses import replace
    result=[]; seen=set(); roots=list(dict.fromkeys(Path(p).resolve() for p in roots))
    for root in roots:
        for entry in discover(root, cache_dir, progress, caption_field, template):
            if entry.path in seen: continue
            seen.add(entry.path)
            name=entry.collection
            if len(roots)>1 or name=='Unsorted photographs':
                name=str(root) if len(roots)>1 else (root.name or str(root))
                if entry.collection!='Unsorted photographs': name+=' / '+entry.collection
            result.append(replace(entry, collection=name))
    return result
