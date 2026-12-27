"""Offline security prototype for the future LTS adapter, NOT a web server.
No live system access. Integration, privileged broker, TLS policy and persistence
must be reviewed before deployment. Uses direct socket peer IP, never proxy headers.
"""
from dataclasses import dataclass
import hashlib, hmac, ipaddress, secrets, threading, time

HOSTS=frozenset({'10.66.66.1:8888','golden-vpn.home.arpa:8888'})
NET=ipaddress.ip_network('10.66.66.0/24')
TTL=900
MAX_SESSIONS=128
MAX_FAILURES=5
WINDOW=300

class Denied(Exception): pass

@dataclass(frozen=True)
class Credential:
    salt:bytes
    digest:bytes
    role:str
    @classmethod
    def create(cls,password,role):
        if role not in ('viewer','admin') or not isinstance(password,str) or not 16<=len(password)<=128: raise ValueError('invalid credential')
        salt=secrets.token_bytes(32)
        return cls(salt,cls.derive(password,salt),role)
    @staticmethod
    def derive(password,salt):
        return hashlib.scrypt(password.encode(),salt=salt,n=2**15,r=8,p=1,dklen=32,maxmem=64*1024*1024)

@dataclass(frozen=True)
class Session:
    peer:str
    host:str
    role:str
    username:str
    csrf:str
    expires:float
    auth_method:str='password'
    wireguard_public_key:str=''

class Gate:
    def __init__(self,accounts,clock=time.monotonic):
        self.accounts=dict(accounts); self.clock=clock; self.sessions={}; self.failed={}; self.disabled=set(); self.lock=threading.RLock()
        self.dummy=Credential.create(secrets.token_hex(32),'viewer')
    @staticmethod
    def check_peer(peer,host):
        try: ip=ipaddress.ip_address(peer)
        except ValueError: raise Denied('forbidden') from None
        if ip not in NET or ip in (NET.network_address,NET.broadcast_address,ipaddress.ip_address('10.66.66.1')) or host not in HOSTS: raise Denied('forbidden')
        return str(ip)
    @staticmethod
    def check_origin(host,origin):
        if origin!='http://'+host: raise Denied('forbidden')
    def _prune(self,now):
        self.sessions={k:v for k,v in self.sessions.items() if v.expires>now}
        self.failed={k:v for k,v in self.failed.items() if v[1]>now}
    def verify_password(self,peer,username,password):
        if not isinstance(username,str) or not isinstance(password,str) or len(username)>64 or len(password)>128: raise Denied('invalid credentials')
        with self.lock:
            now=self.clock(); self._prune(now)
            n,until=self.failed.get(peer,(0,now+WINDOW))
            gn,gu=self.failed.get('global',(0,now+WINDOW))
            if n>=MAX_FAILURES or gn>=30: raise Denied('try later')
            cred=self.accounts.get(username,self.dummy)
            good=hmac.compare_digest(cred.digest,Credential.derive(password,cred.salt))
            if username not in self.accounts or username in self.disabled or not good:
                self.failed[peer]=(n+1,until); self.failed['global']=(gn+1,gu); raise Denied('invalid credentials')
            self.failed.pop(peer,None)
            return cred
    def login(self,peer,host,origin,username,password):
        peer=self.check_peer(peer,host); self.check_origin(host,origin)
        with self.lock:
            cred=self.verify_password(peer,username,password)
            now=self.clock()
            if len(self.sessions)>=MAX_SESSIONS: raise Denied('session limit')
            token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(token.encode()).digest()]=Session(peer,host,cred.role,username,csrf,now+TTL)
            return token,csrf
    def wireguard_login(self,peer,host,public_key):
        # Caller (root broker) must first map socket peer IP to a managed,
        # active WireGuard peer with an explicit dashboard-admin grant.
        # No proxy headers are consulted anywhere in this gate.
        peer=self.check_peer(peer,host)
        if not isinstance(public_key,str) or len(public_key)!=44: raise Denied('forbidden')
        with self.lock:
            if 'admin' not in self.accounts or self.accounts['admin'].role!='admin' or 'admin' in self.disabled: raise Denied('forbidden')
            now=self.clock(); self._prune(now)
            if len(self.sessions)>=MAX_SESSIONS: raise Denied('session limit')
            token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(token.encode()).digest()]=Session(peer,host,'admin','admin',csrf,now+TTL,'wireguard',public_key)
            return token,csrf
    def authorize(self,peer,host,token,*,admin=False,mutation=False,origin=None,csrf=None):
        peer=self.check_peer(peer,host)
        if not isinstance(token,str) or not 32<=len(token)<=128: raise Denied('unauthorized')
        with self.lock:
            self._prune(self.clock()); s=self.sessions.get(hashlib.sha256(token.encode()).digest())
            if s is None or s.peer!=peer or s.host!=host or s.username not in self.accounts or s.username in self.disabled or self.accounts[s.username].role!=s.role: raise Denied('unauthorized')
            if admin or mutation:
                if s.role!='admin': raise Denied('forbidden')
            if mutation:
                self.check_origin(host,origin)
                if not isinstance(csrf,str) or len(csrf)>128 or not hmac.compare_digest(s.csrf,csrf): raise Denied('forbidden')
            return s.role
    def logout(self,peer,host,token,origin,csrf):
        # Logout permitted for either role, but only with the correct session + CSRF.
        self.authorize(peer,host,token)
        self.check_origin(host,origin)
        with self.lock:
            key=hashlib.sha256(token.encode()).digest(); s=self.sessions.get(key)
            if s is None or not isinstance(csrf,str) or not hmac.compare_digest(s.csrf,csrf): raise Denied('forbidden')
            self.sessions.pop(key,None)
