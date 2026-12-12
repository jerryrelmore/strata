"""Kiosk policy, scheduling and local recovery (independent of Qt)."""
import hashlib, hmac, secrets, re, json, os
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
DAYS=('Mon','Tue','Wed','Thu','Fri','Sat','Sun')
ITERATIONS=240_000

def hash_pin(pin):
    if not isinstance(pin,str) or not re.fullmatch(r'[0-9]{4,12}',pin):raise ValueError('PIN must contain 4–12 digits.')
    salt=secrets.token_bytes(16);digest=hashlib.pbkdf2_hmac('sha256',pin.encode(),salt,ITERATIONS)
    return f'pbkdf2-sha256${salt.hex()}${digest.hex()}'

def verify_pin(pin,encoded):
    try:
        scheme,salt,digest=encoded.split('$');salt=bytes.fromhex(salt);digest=bytes.fromhex(digest)
        if scheme!='pbkdf2-sha256' or len(salt)!=16 or len(digest)!=32 or not re.fullmatch(r'[0-9]{4,12}',pin):return False
        return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',pin.encode(),salt,ITERATIONS),digest)
    except (ValueError,TypeError,AttributeError):return False

def valid_hash(encoded):
    return isinstance(encoded,str) and bool(re.fullmatch(r'pbkdf2-sha256\$[0-9a-f]{32}\$[0-9a-f]{64}',encoded))

@dataclass(frozen=True)
class Slot:
    days: tuple
    start: int
    end: int
    playlist: str

def minutes(s):
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',s):raise ValueError('Use 24-hour HH:MM times.')
    h,m=map(int,s.split(':'));return h*60+m

def parse_schedule(text):
    """One row per slot: Mon,Tue 09:00-17:00 | Playlist; * means daily."""
    slots=[]
    for i,line in enumerate(text.splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'):continue
        try:
            left,sep,name=line.partition('|');parts=left.split();
            if len(parts)!=2:raise ValueError('Expected days and time range.')
            days=tuple(range(7)) if parts[0]=='*' else tuple(DAYS.index(d.title()) for d in parts[0].split(','))
            start,end=map(minutes,parts[1].split('-'))
            if start==end:raise ValueError('Start and end must differ.')
            slots.append(Slot(days,start,end,name.strip() if sep else ''))
        except (ValueError,TypeError) as e:raise ValueError(f'Schedule line {i}: {e}') from e
    return slots

def active_slot(slots, now):
    """Return (slot index, opening date, playlist); first matching row wins."""
    m=now.hour*60+now.minute;day=now.weekday()
    for i,s in enumerate(slots):
        if s.start<s.end:
            if day in s.days and s.start<=m<s.end:return (i,now.date().isoformat(),s.playlist)
        else:
            if day in s.days and m>=s.start:return (i,now.date().isoformat(),s.playlist)
            if (day-1)%7 in s.days and m<s.end:return (i,(now.date()-timedelta(days=1)).isoformat(),s.playlist)
    return None

def load_state(path):
    try:
        obj=json.loads(path.read_text(encoding='utf8'))
        return obj if isinstance(obj,dict) else {}
    except (OSError,ValueError):return {}

def save_state(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8');tmp.replace(path)

def recovery_index(entries,base,state,playlist):
    from .exhibitions import path_ref
    if state.get('playlist')!=playlist:return 0
    index=state.get('index',0);ref=state.get('path')
    if type(index) is int and 0<=index<len(entries) and path_ref(base,entries[index].path)==ref:return index
    return next((i for i,e in enumerate(entries) if path_ref(base,e.path)==ref),0)
