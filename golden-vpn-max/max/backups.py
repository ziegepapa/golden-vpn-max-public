"""Private local config snapshots, never extraction onto live paths."""
import hashlib,io,json,os,re,sqlite3,tarfile,time,secrets,tempfile
from pathlib import Path
from safeio import read,write,remove,mkdir,directory
from model import Refused
PREFIX=re.compile(r'\d{8}T\d{6}Z(?:-[a-f0-9]{8})?\.tar\.gz\Z')
MAX=32*1024*1024
FIXED=['/etc/wireguard/wg0.conf','/etc/unbound/unbound.conf.d/golden-clean.conf','/etc/pihole/pihole.toml','/etc/sysctl.d/91-golden-clean.conf','/opt/golden-clean/wan','/etc/systemd/system/wg-quick@wg0.service.d/golden-clean.conf','/etc/systemd/system/pihole-FTL.service.d/golden-clean.conf']
class Backups:
    def __init__(self,dir,collect): self.dir=Path(dir); self.collect=collect; mkdir(self.dir)
    def archives(self):
        return [p.name for p in sorted([p for p in self.dir.iterdir() if PREFIX.fullmatch(p.name)],key=lambda p:(p.lstat().st_mtime_ns,p.name),reverse=True)]
    def fingerprint(self,n):
        def sig(p):
            s=p.lstat()
            return s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_mode,s.st_uid,s.st_gid,s.st_nlink
        return sig(self.dir/n),sig(self.dir/(n+'.sha256'))
    def verify(self,n):
        if not isinstance(n,str) or not PREFIX.fullmatch(n):raise Refused('Bản backup không hợp lệ.')
        from encrypted_backup import checksum,inspect_tar
        fp=self.fingerprint(n)
        cache=self.__dict__.setdefault('_verified',{})
        if n in cache and cache[n][0]==fp:return dict(cache[n][1])
        try:
            sha=checksum(self.dir/n,MAX)[0]
            if read(self.dir/(n+'.sha256'),limit=256).decode().split()!=[sha,n]:raise Refused('Checksum backup không khớp.')
            result=inspect_tar(self.dir/n,legacy=True)
        except (tarfile.TarError,EOFError,OSError) as exc:raise Refused('Backup không đọc được.') from exc
        if self.fingerprint(n)!=fp:raise Refused('Backup thay đổi.')
        if len(cache)>=32:cache.pop(next(iter(cache)))
        result['rehearsal']='VIRTUAL_ONLY'
        cache[n]=(fp,dict(result))
        return result
    def rehearsal(self,n):
        from encrypted_backup import inspect_tar
        result=self.verify(n)
        with tempfile.TemporaryDirectory(prefix='.restore-test-',dir=self.dir) as temp:
            inspect_tar(self.dir/n,Path(temp),legacy=True)
        return {**result,'rehearsal':'ISOLATED_FILES_ONLY'}
    def create(self):
        from encrypted_backup import checksum
        n=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'-'+secrets.token_hex(4)+'.tar.gz'
        with tempfile.TemporaryDirectory(dir=self.dir,prefix='.build-') as scratch:
            tmp=Path(scratch)/'archive'
            with tmp.open('xb') as f:
                os.fchmod(f.fileno(),0o600)
                with tarfile.open(fileobj=f,mode='w|gz') as t:
                    manifest={};total=0
                    items=self.collect()
                    for name,blocks in (items.items() if isinstance(items,dict) else items):
                        if len(manifest)>=1023 or name in manifest or name=='golden-manifest.json':raise Refused('Backup vượt giới hạn hoặc trùng mục.')
                        digest=hashlib.sha256()
                        with tempfile.TemporaryFile(dir=scratch) as staged:
                            for block in ((blocks,) if isinstance(blocks,bytes) else blocks):
                                total+=len(block)
                                if total>MAX:raise Refused('Backup vượt giới hạn.')
                                staged.write(block);digest.update(block)
                            m=tarfile.TarInfo(name);m.mode=0o600;m.size=staged.tell()
                            staged.seek(0);t.addfile(m,staged)
                        manifest[name]=digest.hexdigest()
                    blob=json.dumps(manifest,sort_keys=True).encode()
                    if total+len(blob)>MAX or len(blob)>256*1024:raise Refused('Backup vượt giới hạn.')
                    m=tarfile.TarInfo('golden-manifest.json');m.mode=0o600;m.size=len(blob)
                    t.addfile(m,io.BytesIO(blob))
                f.flush();os.fsync(f.fileno())
            digest=checksum(tmp,MAX)[0]
            write(self.dir/(n+'.sha256'),(digest+'  '+n+'\n').encode())
            os.replace(tmp,self.dir/n)
            fd=directory(self.dir)
            try:os.fsync(fd)
            finally:os.close(fd)
        self.verify(n)
        # Keep seven *verified* new snapshots; old v1.2 archives are never pruned by migration.
        good=[]
        for candidate in self.archives():
            if '-' not in candidate: continue
            try: self.verify(candidate); good.append(candidate)
            except Exception: continue
        for candidate in good[7:]:
            remove(self.dir/candidate); remove(self.dir/(candidate+'.sha256'))
        return n
    def latest(self):
        for n in self.archives():
            try: self.verify(n); return n
            except Exception: continue
        raise Refused('Chưa có backup xác thực.')

def file_blocks(p,owner,private,marks):
    import stat
    fd=directory(p.parent,private,owners={owner,0})
    try:src=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    finally:os.close(fd)
    with os.fdopen(src,'rb') as f:
        st=os.fstat(src)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid not in (0,owner) or st.st_mode&(0o077 if private else 0o022):
            raise Refused('Nguồn backup không an toàn.')
        marks[p]=(st.st_dev,st.st_ino,st.st_ctime_ns,st.st_size)
        while True:
            block=f.read(128*1024)
            if not block:break
            yield block

def policy_blocks():
    from contextlib import closing
    with closing(sqlite3.connect('file:/etc/pihole/gravity.db?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        db.execute('BEGIN')
        yield b'{'
        for i,k in enumerate(('adlist','domainlist','group','adlist_by_group','domainlist_by_group','client','client_by_group')):
            yield ((',' if i else '')+json.dumps(k)+':[').encode()
            for j,row in enumerate(db.execute('SELECT * FROM "'+k+'" LIMIT 10001')):
                if j>=10000:raise Refused('Chính sách DNS vượt giới hạn.')
                yield ((',' if j else '')+json.dumps(dict(row))).encode()
            yield b']'
        yield b'}'

def collect_live(model):
    import pwd
    marks={}
    for path in FIXED:
        owner=pwd.getpwnam('pihole').pw_uid if path=='/etc/pihole/pihole.toml' else 0
        yield path.lstrip('/'),file_blocks(Path(path),owner,path.startswith('/etc/wireguard/'),marks)
    for p in (model.db,model.dir/'auth.json',model.dir/'settings.json',Path('/var/lib/golden-clean/state.json'),Path('/var/lib/golden-clean/telegram.json')):
        if p.parent!=model.dir and not p.exists():continue
        yield str(p).lstrip('/'),file_blocks(p,0,True,marks)
    yield 'golden-dns-policy.json',policy_blocks()
    yield 'golden-recovery-scope.json',json.dumps({'version':'1.4','scope':'VPN_CONFIG_ONLY','restore':'ISOLATED_FILES_ONLY','not_replayed':['auth credentials','retired peers','machine identity','checkpoint','telegram tokens']}).encode()
    model.check(model.readconf())
    for p,mark in marks.items():
        st=p.lstat()
        if mark!=(st.st_dev,st.st_ino,st.st_ctime_ns,st.st_size):raise Refused('Cấu hình thay đổi trong lúc backup; thử lại.')
