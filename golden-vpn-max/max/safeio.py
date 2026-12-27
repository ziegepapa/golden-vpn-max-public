"""Private, owner-checked filesystem primitives. No path supplied by HTTP is accepted here."""
import os, stat, tempfile, json
from pathlib import Path
LIMIT=16*1024*1024

def directory(p, private=True, owners=None):
    p=Path(p)
    if not p.is_absolute(): raise ValueError('absolute path required')
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY)
    try:
        for i,part in enumerate(p.parts[1:]):
            if part in ('.','..'): raise ValueError('invalid path')
            nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd); fd=nxt
            s=os.fstat(fd)
            if s.st_uid not in ({0,os.geteuid()} if owners is None else owners|{0,os.geteuid()}): raise ValueError('invalid owner')
            if s.st_mode&0o022 and not (s.st_uid==0 and s.st_mode&stat.S_ISVTX): raise ValueError('unsafe parent')
        s=os.fstat(fd)
        if private and (s.st_uid!=os.geteuid() or s.st_mode&0o077): raise ValueError('unsafe private directory')
        return fd
    except BaseException:
        os.close(fd); raise

def read(p,private=True,limit=LIMIT,owners=None):
    p=Path(p); fd=directory(p.parent,private,owners)
    try:
        f=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(f,'rb') as stream:
            s=os.fstat(stream.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid not in (owners if owners is not None else {os.geteuid()}) or s.st_mode&(0o077 if private else 0o022) or s.st_size>limit: raise ValueError('unsafe file')
            data=stream.read(limit+1)
            if len(data)>limit: raise ValueError('file too large')
            return data
    finally: os.close(fd)

def write(p,data,private=True,mode=0o600):
    p=Path(p); fd=directory(p.parent,private); name='.tmp-'+os.urandom(16).hex()
    try:
        try: read(p,private)
        except FileNotFoundError: pass
        f=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode,dir_fd=fd)
        with os.fdopen(f,'wb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(name,p.name,src_dir_fd=fd,dst_dir_fd=fd); os.fsync(fd)
    finally:
        try: os.unlink(name,dir_fd=fd)
        except FileNotFoundError: pass
        os.close(fd)

def remove(p):
    p=Path(p); fd=directory(p.parent)
    try:
        read(p); os.unlink(p.name,dir_fd=fd); os.fsync(fd)
    finally: os.close(fd)

def get(p): return json.loads(read(p))
def put(p,d): write(p,json.dumps(d,ensure_ascii=False,separators=(',',':')).encode())

def mkdir(p):
    p=Path(p); fd=directory(p.parent,False)
    try:
        try: os.mkdir(p.name,0o700,dir_fd=fd)
        except FileExistsError: pass
        os.fsync(fd)
    finally: os.close(fd)
    os.close(directory(p))
