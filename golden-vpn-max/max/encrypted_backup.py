"""AES-256-GCM encrypted export + verified isolated rehearsal, never applies live config.
Only ciphertext is exported; bounded, session-bound, expiring downloads."""
import contextlib,gzip,hashlib,hmac,io,json,os,re,shutil,stat,tarfile,tempfile,time,secrets,threading
from pathlib import Path
from safeio import directory,mkdir,read
from model import Refused
from backups import MAX,PREFIX
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
from cryptography.exceptions import InvalidTag

LIMIT=MAX+1024*1024
CHUNK=256*1024
TTL=600
ID=re.compile(r'[a-f0-9]{32}\Z')
SHA=re.compile(r'[a-f0-9]{64}\Z')
URL=re.compile(r'/backup-export/([a-f0-9]{32})\.gvb\Z')
def password_ok(p):
    return isinstance(p,str) and 16<=len(p)<=128 and not any(c in p for c in ('\x00','\n','\r'))
def resources(path):
    try:
        mem=next(int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
        if mem<160*1024 or shutil.disk_usage(path).free<160*1024*1024: raise ValueError()
    except Exception: raise Refused('Chưa đủ RAM hoặc đĩa cho backup mã hóa; bản hiện có vẫn được giữ.') from None

@contextlib.contextmanager
def opened(p,limit=LIMIT):
    p=Path(p); fd=directory(p.parent)
    try: f=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    finally: os.close(fd)
    with os.fdopen(f,'rb') as src:
        s=os.fstat(src.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.geteuid() or s.st_mode&0o077 or not 0<=s.st_size<=limit: raise Refused('File backup không an toàn.')
        yield src,s.st_size

def file_identity(st):
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode,st.st_uid,st.st_gid,st.st_nlink)

def checksum(p,limit=LIMIT):
    with opened(p,limit) as (f,size):
        h=hashlib.sha256(); count=0
        for b in iter(lambda:f.read(CHUNK),b''):
            count+=len(b)
            if count>size: raise Refused('Backup thay đổi trong lúc kiểm tra.')
            h.update(b)
        if count!=size: raise Refused('Backup thay đổi trong lúc kiểm tra.')
    return h.hexdigest(),size

def safe_member(n):
    return isinstance(n,str) and re.fullmatch(r'[A-Za-z0-9_+./@-]{1,250}',n) and not n.startswith('/') and all(x not in ('','..','.') for x in n.split('/'))

class BoundedInflate:
    def __init__(self,src): self.src=src; self.left=MAX+2*1024*1024
    def read(self,n):
        if n<0 or n>self.left: raise Refused("Backup vượt giới hạn giải nén.")
        b=self.src.read(n); self.left-=len(b); return b

def inspect_tar(path,output=None,legacy=False):
    """Streaming bounded verification, optional private scratch tree. No extractall."""
    found={}; total=0; manifest=None
    with opened(path,MAX) as (src,_),gzip.GzipFile(fileobj=src) as gz,tarfile.open(fileobj=BoundedInflate(gz),mode='r|') as t:
        for m in t:
            if not m.isfile() or not safe_member(m.name) or m.name in found or len(found)>=1024 or m.size<0 or total+m.size>MAX: raise Refused('Backup có thành phần không an toàn.')
            total+=m.size
            if m.name=='golden-manifest.json' and m.size>256*1024: raise Refused('Manifest quá lớn.')
            h=hashlib.sha256(); count=0; collect=bytearray() if m.name=='golden-manifest.json' else None
            with contextlib.ExitStack() as stack:
                f=stack.enter_context(t.extractfile(m))
                target=None
                if output is not None:
                    dest=output/m.name; dest.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
                    target=stack.enter_context(dest.open('xb')); os.chmod(dest,0o600)
                while count<m.size:
                    b=f.read(min(CHUNK,m.size-count))
                    if not b: raise Refused('Backup thiếu dữ liệu.')
                    count+=len(b); h.update(b)
                    if collect is not None: collect.extend(b)
                    if target is not None: target.write(b)
                if f.read(1): raise Refused('Backup vượt kích thước.')
            found[m.name]=h.hexdigest()
            if collect is not None: manifest=json.loads(collect)
            if output is not None and checksum(dest,MAX)[0]!=h.hexdigest(): raise Refused('File thử không khớp.')
    if legacy and 'golden-manifest.json' not in found:return {'entries':len(found),'manifest':False}
    if manifest is None: raise Refused('Bản cũ không có manifest từng file; tạo backup mới trước khi xuất.')
    found.pop('golden-manifest.json',None)
    if not isinstance(manifest,dict) or manifest!=found: raise Refused('Hash từng file không khớp.')
    return {'entries':len(found),'manifest':True}

MAGIC=b'GOLDEN-BACKUP\x01'
SALT=16
NONCE=12
TAG=16
HEADER=len(MAGIC)+SALT+NONCE

def crypto(src,dst,phrase,encrypt):
    """Versioned envelope: MAGIC | salt | nonce | ciphertext | GCM tag.
    Header is AAD. Scrypt N=32768 r=8 p=1, key=32 bytes.
    Decrypts only to caller's private staging; verifies the tag before returning.
    """
    if not password_ok(phrase): raise Refused('Passphrase backup cần 16–128 ký tự, không xuống dòng.')
    created=False
    try:
        with opened(src,MAX if encrypt else LIMIT) as (f,size),dst.open('xb') as out:
            created=True
            os.chmod(dst,0o600)
            if encrypt:
                salt=secrets.token_bytes(SALT); nonce=secrets.token_bytes(NONCE)
                header=MAGIC+salt+nonce; out.write(header)
                remaining=size
            else:
                if size<=HEADER+TAG or size-HEADER-TAG>MAX: raise ValueError()
                header=f.read(HEADER)
                if len(header)!=HEADER or not header.startswith(MAGIC): raise ValueError()
                salt=header[len(MAGIC):len(MAGIC)+SALT]; nonce=header[-NONCE:]
                remaining=size-HEADER-TAG
                f.seek(-TAG,os.SEEK_END); tag=f.read(TAG); f.seek(HEADER)
            k=hashlib.scrypt(phrase.encode('utf-8'),salt=salt,n=32768,r=8,p=1,dklen=32,maxmem=64*1024*1024)
            cipher=Cipher(algorithms.AES(k),modes.GCM(nonce) if encrypt else modes.GCM(nonce,tag))
            context=cipher.encryptor() if encrypt else cipher.decryptor()
            context.authenticate_additional_data(header)
            while remaining:
                b=f.read(min(CHUNK,remaining))
                if not b: raise ValueError()
                remaining-=len(b);out.write(context.update(b))
            out.write(context.finalize())
            if encrypt:
                if f.read(1): raise ValueError()
                out.write(context.tag)
            elif f.read(TAG)!=tag or f.read(1): raise ValueError()
            out.flush();os.fsync(out.fileno())
        if not 0<dst.stat().st_size<=(LIMIT if encrypt else MAX): raise ValueError()
    except (ValueError,InvalidTag,OSError,MemoryError,OverflowError):
        if created: dst.unlink(missing_ok=True)
        raise Refused('Mã hóa/giải mã chưa đạt; kiểm tra passphrase, tài nguyên và tính toàn vẹn.') from None

def verified_rehearsal(path,expected,phrase,scratch):
    if not isinstance(expected,str) or not SHA.fullmatch(expected) or not hmac.compare_digest(checksum(path)[0],expected): raise Refused('SHA256 archive mã hóa không khớp.')
    resources(scratch)
    with tempfile.TemporaryDirectory(prefix='.work-',dir=scratch) as task:
        root=Path(task)
        plain=root/'payload.tar.gz'; crypto(path,plain,phrase,False)
        if not hmac.compare_digest(checksum(path)[0],expected): raise Refused('Archive thay đổi trong khi kiểm tra.')
        tree=root/'isolated'; tree.mkdir(mode=0o700)
        result=inspect_tar(plain,tree)
        # Context removes every staged file on success or exception. Never writes live.
    return {**result,'rehearsal':'ISOLATED_FILES_ONLY','rollback':'STAGING_REMOVED','actual_restore':'NOT_TESTED'}

class Exports:
    def __init__(self,dir,backup,clock=time.monotonic):
        self.dir=Path(dir); self.backup=backup; self.clock=clock; self.tickets={}; self.history={}; self.lock=threading.RLock(); mkdir(self.dir)
        # Discard only artifacts created by this component after an interrupted process.
        for p in self.dir.iterdir():
            if re.fullmatch(r'[a-f0-9]{32}\.gvb',p.name) and not p.is_symlink() and p.is_file(): p.unlink()
            elif re.fullmatch(r'\.work-[A-Za-z0-9_]+',p.name) and not p.is_symlink() and p.is_dir(): shutil.rmtree(p)
    def clean(self):
        with self.lock:
            for ident,t in list(self.tickets.items()):
                if self.clock()>=t['expires']:
                    (self.dir/(ident+'.gvb')).unlink(missing_ok=True); self.tickets.pop(ident,None)
    def issue(self,n,phrase,token):
        self.clean()
        if len(self.tickets)>=2: raise Refused('Đang có bản xuất chờ tải; đợi tối đa 10 phút rồi thử lại.')
        if not isinstance(n,str) or not PREFIX.fullmatch(n): raise Refused('Chọn backup hợp lệ.')
        if not password_ok(phrase): raise Refused('Passphrase backup cần 16–128 ký tự.')
        resources(self.dir)
        src=self.backup.dir/n; sha,size=checksum(src,MAX)
        if read(self.backup.dir/(n+'.sha256'),limit=256).decode().split()!=[sha,n]: raise Refused('Checksum backup không khớp.')
        if not self.backup.verify(n)['manifest']:raise Refused('Tạo backup mới có manifest trước khi xuất.')
        ident=secrets.token_hex(16); final=self.dir/(ident+'.gvb')
        with tempfile.TemporaryDirectory(prefix='.work-',dir=self.dir) as task:
            root=Path(task)
            enc=root/'encrypted'; decoded=root/'decoded'
            crypto(src,enc,phrase,True); crypto(enc,decoded,phrase,False)
            if checksum(decoded,MAX)!=(sha,size): raise Refused('Bản mã hóa giải mã không khớp nguồn.')
            tree=root/'isolated'; tree.mkdir(mode=0o700)
            proof=inspect_tar(decoded,tree)
            digest,length=checksum(enc)
            os.replace(enc,final)
        identity=file_identity(final.lstat()); session=hashlib.sha256(token.encode()).digest(); created=int(time.time())
        # Unique display filename for repeated exports of the same internal backup.
        filename=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime(created))+'-'+ident[:8]+'.tar.gz.gvb'
        t={'id':ident,'identity':identity,'session':session,'expires':self.clock()+TTL,'sha256':digest,'size':length,'name':filename,'source':n,'created_at':created,'rehearsal_at':created,'rehearsal_kind':'EXPORT','entries':proof['entries'],'requested':False,'chunks':set()}
        with self.lock:
            self.tickets[ident]=t
            self.history.pop(session,None); self.history[session]=t
            # Session-bound metadata only, bounded even after ticket expiry.
            if len(self.history)>256:self.history.pop(next(iter(self.history)))
            return self.summary(t)
    def summary(self,t):
        remaining=max(0,int(t['expires']-self.clock()))
        available=remaining>0 and self.tickets.get(t['id']) is t
        try:
            s=(self.dir/(t['id']+'.gvb')).lstat()
            available=available and stat.S_ISREG(s.st_mode) and s.st_size==t['size'] and s.st_uid==os.geteuid() and not s.st_mode&0o077 and s.st_nlink==1 and file_identity(s)==t['identity']
        except OSError:available=False
        # All broker chunks issued != Safari actually saved the attachment.
        supplied=len(t['chunks'])==(t['size']+CHUNK-1)//CHUNK
        return {**{k:t[k] for k in ('id','sha256','size','name','source','created_at','rehearsal_at','rehearsal_kind','entries')},'expires_in':remaining if available else 0,'link_state':'READY' if available else 'EXPIRED' if remaining==0 else 'UNAVAILABLE','status':'ENCRYPTED_VERIFIED','rehearsal':'ISOLATED_FILES_ONLY','download_state':'PROVIDED' if supplied else 'REQUESTED' if t['requested'] else 'NOT_REQUESTED','url':'/backup-export/'+t['id']+'.gvb' if available else None}
    def latest(self,token):
        with self.lock:
            t=self.history.get(hashlib.sha256(token.encode()).digest())
            return self.summary(t) if t else None
    def ticket(self,ident,token):
        self.clean()
        if not isinstance(ident,str) or not ID.fullmatch(ident): raise Refused('Bản xuất không hợp lệ.')
        with self.lock:
            t=self.tickets.get(ident)
            if not t or not hmac.compare_digest(t['session'],hashlib.sha256(token.encode()).digest()): raise Refused('Bản xuất hết hạn hoặc không thuộc phiên này.')
            return t
    def info(self,ident,token):
        t=self.ticket(ident,token)
        try:
            with opened(self.dir/(ident+'.gvb')) as (f,size):
                if size!=t['size'] or file_identity(os.fstat(f.fileno()))!=t['identity']:raise Refused('Bản xuất đã thay đổi.')
        except OSError:raise Refused('Bản xuất không khả dụng.') from None
        with self.lock:t['requested']=True
        return {k:t[k] for k in ('sha256','size','name')}
    def chunk(self,ident,token,offset):
        t=self.ticket(ident,token)
        if type(offset)!=int or not 0<=offset<t['size'] or offset%CHUNK: raise Refused('Vị trí tải không hợp lệ.')
        with opened(self.dir/(ident+'.gvb')) as (f,size):
            if size!=t['size'] or file_identity(os.fstat(f.fileno()))!=t['identity']: raise Refused('Bản xuất đã thay đổi.')
            f.seek(offset); data=f.read(min(CHUNK,size-offset))
            if file_identity(os.fstat(f.fileno()))!=t['identity']:raise Refused('Bản xuất đã thay đổi.')
        if len(data)!=min(CHUNK,t['size']-offset):raise Refused('Dữ liệu bản xuất không đầy đủ.')
        with self.lock:
            t['requested']=True; t['chunks'].add(offset)
        return data
    def rehearsal(self,ident,token,expected,phrase):
        t=self.ticket(ident,token)
        if expected!=t['sha256']: raise Refused('SHA256 bản xuất không khớp.')
        result=verified_rehearsal(self.dir/(ident+'.gvb'),expected,phrase,self.dir)
        with self.lock:
            t['rehearsal_at']=int(time.time());t['rehearsal_kind']='EXPLICIT'
            return {**result,'id':ident,'sha256':expected,'rehearsal_at':t['rehearsal_at']}
