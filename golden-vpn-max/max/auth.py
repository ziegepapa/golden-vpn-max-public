"""One fixed admin; viewer lifecycle; atomic root-owned credential storage."""
import hashlib,hmac,re,secrets,time
from auth_boundary import Credential,Gate,Denied
from safeio import get,put

def decode(d):
    accounts={k:Credential(bytes.fromhex(v['salt']),bytes.fromhex(v['digest']),v['role']) for k,v in d['accounts'].items()}
    disabled=set(d.get('disabled',[]))
    if 'admin' not in accounts or accounts['admin'].role!='admin' or 'admin' in disabled or not disabled<=accounts.keys() or any(v.role!='viewer' for k,v in accounts.items() if k!='admin'): raise Denied('invalid account store')
    return accounts,disabled,d.get('failed',{})

class Auth(Gate):
    def __init__(self,path,clock=time.time):
        self.path=path
        accounts,disabled,failed=decode(get(path))
        super().__init__(accounts,clock=clock)
        self.disabled=disabled; self.failed=failed; self.closed=False; self.events=get(path).get("events",[])[-120:]
    def serialized(self,accounts=None):
        return {k:{'salt':v.salt.hex(),'digest':v.digest.hex(),'role':v.role} for k,v in (self.accounts if accounts is None else accounts).items()}
    def persist(self,accounts=None,disabled=None,action=None):
        if self.closed: raise Denied("credential store unavailable")
        accounts=self.accounts if accounts is None else accounts
        disabled=self.disabled if disabled is None else disabled
        events=self.events if not action else (self.events+[{'time':time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),'action':action,'target':'Tài khoản','severity':'info','remote':'admin','detail':'Đã xác nhận thao tác'}])[-120:]
        try: put(self.path,{'accounts':self.serialized(accounts),'failed':self.failed,'disabled':sorted(disabled),'events':events})
        except BaseException:
            # write may have reached rename before a filesystem error. Never issue a session
            # or claim change success on an uncertain commit; reload authoritative disk state.
            self.sessions.clear()
            try:
                d=get(self.path); self.accounts,self.disabled,self.failed=decode(d); self.events=d.get("events",[])[-120:]
            except Exception:
                self.accounts={}; self.disabled=set(); self.failed={}; self.closed=True
            raise
        self.accounts=accounts; self.disabled=disabled; self.events=events
    def login(self,*a):
        with self.lock:
            if self.closed: raise Denied("credential store unavailable")
            try: return super().login(*a)
            finally: self.persist()
    def session(self,peer,host,token):
        with self.lock:
            self.authorize(peer,host,token)
            return self.sessions[hashlib.sha256(token.encode()).digest()]
    def wireguard_login(self,peer,host,public_key):
        with self.lock:
            if self.closed: raise Denied('credential store unavailable')
            return super().wireguard_login(peer,host,public_key)
    def reauth(self,peer,host,token,password,confirm=False):
        with self.lock:
            s=self.session(peer,host,token)
            if s.role!='admin': raise Denied('forbidden')
            if getattr(s,'auth_method','password')=='wireguard':
                if confirm is not True: raise Denied('confirmation required')
                return
            try: self.verify_password(s.peer,s.username,password)
            finally: self.persist()
    def matches_admin_password(self,value):
        if not isinstance(value,str) or not 16<=len(value)<=128: return False
        with self.lock:
            cred=self.accounts['admin']
            return hmac.compare_digest(cred.digest,Credential.derive(value,cred.salt))
    def revoke(self,username):
        with self.lock: self.sessions={k:v for k,v in self.sessions.items() if v.username!=username}
    @staticmethod
    def viewer_name(name):
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9]{1,32}',name) or name.lower()=='admin': raise Denied('invalid account')
        return name
    def add_viewer(self,name,password):
        name=self.viewer_name(name)
        with self.lock:
            if len(self.accounts)>=16 or any(k.lower()==name.lower() for k in self.accounts): raise Denied('account exists or limit')
            accounts=dict(self.accounts); accounts[name]=Credential.create(password,'viewer')
            self.persist(accounts,action="account.viewer.create")
    def account_list(self):
        with self.lock:
            self._prune(self.clock())
            return [{'username':k,'role':v.role,'disabled':k in self.disabled,'sessions':sum(s.username==k for s in self.sessions.values())} for k,v in sorted(self.accounts.items())]
    def change_admin(self,password):
        with self.lock:
            if not isinstance(password,str) or not 16<=len(password)<=128: raise Denied('invalid password')
            old=self.accounts['admin']
            if hmac.compare_digest(old.digest,Credential.derive(password,old.salt)): raise Denied('new password required')
            accounts=dict(self.accounts); accounts['admin']=Credential.create(password,'admin')
            self.persist(accounts,action='account.admin.password'); self.revoke('admin')
    def manage_viewer(self,action,name,password=None):
        name=self.viewer_name(name)
        with self.lock:
            if name not in self.accounts or self.accounts[name].role!='viewer': raise Denied('invalid account')
            accounts=dict(self.accounts); disabled=set(self.disabled)
            if action=='reset': accounts[name]=Credential.create(password,'viewer')
            elif action=='disable': disabled.add(name)
            elif action=='enable': disabled.discard(name)
            elif action=='delete': del accounts[name]; disabled.discard(name)
            else: raise Denied('invalid action')
            self.persist(accounts,disabled,action="account.viewer."+action); self.revoke(name)
    def revoke_confirmed(self,name):
        with self.lock:
            self.persist(action="account.session.revoke"); self.revoke(name)

def initialize(path,password):
    c=Credential.create(password,'admin')
    put(path,{'accounts':{'admin':{'salt':c.salt.hex(),'digest':c.digest.hex(),'role':'admin'}},'failed':{},'disabled':[],'events':[]})
