"""Caption-source identifiers and EXIF field resolution (no Qt dependency)."""
from PIL import ExifTags

CAPTION_CHOICES = [
    ('Auto — ImageDescription first (with fallbacks)', 'Auto'),
    ('EXIF ImageDescription', 'ImageDescription'),
    ('EXIF UserComment', 'UserComment'),
    ('Windows XPComment', 'XPComment'),
    ('Windows XPTitle', 'XPTitle'),
    ('Windows XPSubject', 'XPSubject'),
    ('Windows XPKeywords', 'XPKeywords'),
    ('Windows XPAuthor', 'XPAuthor'),
    ('EXIF Artist', 'Artist'),
    ('EXIF Copyright', 'Copyright'),
    ('EXIF DateTimeOriginal', 'DateTimeOriginal'),
    ('EXIF DocumentName', 'DocumentName'),
    ('PNG Description', 'PNG Description'),
    ('IPTC Caption / Abstract', 'IPTC Caption'),
    ('XMP Description', 'XMP Description'),
]
NAMES = {name.casefold(): tag for tag, name in ExifTags.TAGS.items()}
NAMES.update({'imagedescription': 270, 'usercomment': 37510, 'xpcomment': 40092,
              'xptitle': 40091, 'xpauthor': 40093, 'xpkeywords': 40094,
              'xpsubject': 40095, 'documentname': 269})
SPECIAL = {v.casefold(): v for _, v in CAPTION_CHOICES if v in ('Auto', 'PNG Description', 'IPTC Caption', 'XMP Description')}


def exif_tag(value):
    name = value.strip()
    if name.casefold().startswith('exif:'):
        name = name[5:].strip()
    try:
        tag = int(name, 16 if name.lower().startswith('0x') else 10)
    except ValueError:
        tag = NAMES.get(name.casefold())
    if tag is None or not 0 <= tag <= 65535:
        raise ValueError('Enter a recognized EXIF tag name or a numeric tag ID (0–65535, decimal or hexadecimal).')
    return tag


def normalize_field(value):
    if not isinstance(value, str):
        raise ValueError('Caption source must be text.')
    name = value.strip()
    if name.casefold() in SPECIAL:
        return SPECIAL[name.casefold()]
    tag = exif_tag(name)
    return ExifTags.TAGS.get(tag, str(tag))
