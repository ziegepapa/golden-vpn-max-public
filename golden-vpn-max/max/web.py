"""Non-root VPN-only web adapter for the LTS frontend. Uses fixed broker RPC."""
import base64, html, http.cookies, ipaddress, json, os, re, secrets, socket, sys, threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from broker import rpc,DOWNLOAD,GETS,POSTS,EXPORT_URL,CHUNK,PASSWORD_FALLBACK_ROUTE,ASSET_ADMISSION_ROUTE
HERE=Path(__file__).resolve().parent
SERVER='10.66.66.1'
HOSTS={'10.66.66.1:8888','golden-vpn.home.arpa:8888'}
ASSETS={x:'/static/'+x for x in ('golden-final.css','golden-final.js','e5-dashboard-card.css','e5-dashboard-card.js','session.js')}
FILES={v:HERE/'static'/k for k,v in ASSETS.items()}
PAGES={'/':'lts.html','/studio':'lts.html','/devices':'device_manager_final.html','/device-manager':'device_manager_final.html','/static/e5.html':'../static/e5.html'}
LOGIN='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Golden VPN Max</title><link rel="stylesheet" href="/static/golden-final.css"><div class="app login-app"><div class="hero glass login-card"><div class="eyebrow">GOLDEN VPN MAX · v1.4</div><h1>Đăng nhập</h1><p>Quản lý VPN an toàn. Chỉ tài khoản được cấp quyền mới có thể quản trị.</p><form id="loginForm" method="post" action="/api/login" class="form"><label>Tài khoản<input name="username" value="admin" required autocomplete="username" autocapitalize="off" spellcheck="false"></label><label>Mật khẩu<input type="password" name="password" required autocomplete="current-password"></label><button class="primary" type="submit" disabled>Đăng nhập</button></form><noscript>Vui lòng bật JavaScript để đăng nhập. Không gửi mật khẩu khi giao diện chưa tải xong.</noscript><p id="loginError" role="status"></p></div></div><script src="/static/session.js"></script></html>'''
def peer_ok(ip):
    try: return ipaddress.IPv4Address(ip) in ipaddress.ip_network('10.66.66.0/24') and ip not in ('10.66.66.0','10.66.66.1','10.66.66.255')
    except ValueError: return False
def page(file,session,brand='Golden VPN Max'):
    s=(HERE/'templates'/file).read_text()
    n=secrets.token_urlsafe(24)
    s=s.replace('<script>',f'<script nonce="{n}">')
    s=s.replace('Golden VPN Max',html.escape(brand))
    meta=f'<meta name="golden-csrf" content="{html.escape(session["csrf"],quote=True)}"><meta name="golden-role" content="{session["role"]}"><meta name="golden-auth" content="{html.escape(session.get("auth_method","password"),quote=True)}"><script src="/static/session.js"></script>'
    role=session['role']
    if role not in ('admin','viewer'): raise ValueError('invalid role')
    # Server-supplied role and early CSS cover both dashboard and standalone Devices.
    s=s.replace('<body>',f'<body data-golden-role="{role}">',1)
    style='<style>body[data-golden-role="viewer"] [data-admin-only]{display:none!important}</style>'
    # Start authenticated, single-use state read while the parser discovers CSS.
    marker='<link rel="stylesheet"'
    if marker in s:s=s.replace(marker,meta+style+marker,1)
    else:s=s.replace('</head>',meta+style+'</head>',1)
    return s,n
class Handler(BaseHTTPRequestHandler):
    server_version='GoldenVPN'; sys_version=''
    def setup(self):
        super().setup(); self.connection.settimeout(8)
    def log_message(self,*a): pass
    def headers_unique(self,k):
        a=self.headers.get_all(k,[])
        if len(a)>1: raise ValueError('duplicate')
        return a[0] if a else ''
    def send(self,status,data,typ='application/json',nonce=None,cookie=None,location=None,attachment=None):
        if isinstance(data,dict): data=json.dumps(data,ensure_ascii=False).encode()
        elif isinstance(data,str): data=data.encode()
        self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('Pragma','no-cache'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY'); self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'"+(f" 'nonce-{nonce}'" if nonce else '')+"; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'")
        if cookie is not None: self.send_header('Set-Cookie','golden_session='+cookie+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+('900' if cookie else '0'))
        if location: self.send_header('Location',location)
        if attachment: self.send_header('Content-Disposition',f'attachment; filename="{attachment}"')
        self.end_headers(); self.wfile.write(data)
    def call(self,route,method,b=None):
        jar=http.cookies.SimpleCookie(); jar.load(self.headers_unique('Cookie'))
        token=jar['golden_session'].value if 'golden_session' in jar else ''
        return rpc(dict(route=route,method=method,b=b or {},peer=self.client_address[0],host=self.headers_unique('Host'),token=token,origin=self.headers_unique('Origin'),csrf=self.headers_unique('X-Golden-CSRF')))
    def handle_route(self,method):
        try:
            host=self.headers_unique('Host'); peer=self.client_address[0]; url=urlsplit(self.path); route=url.path
            if host not in HOSTS or url.scheme or url.netloc or len(self.path)>1024 or self.headers_unique('Transfer-Encoding'): raise ValueError
            if route=='/healthz' and method=='GET' and peer==SERVER:
                h=rpc({'method':'HEALTH'}); return self.send(200 if h['ok'] else 503,{'ok':h['ok'],'fresh':h['fresh']})
            if not peer_ok(peer): return self.send(403,{'ok':False})
            if self.headers_unique('Sec-Fetch-Site') not in ('','same-origin','none'): return self.send(403,{'ok':False})
            if route=='/healthz' and method=='GET':
                h=self.call(route,method)
                if set(h)!= {'ok','fresh'} or any(type(h[k]) is not bool for k in ('ok','fresh')):
                    return self.send(403,{'ok':False})
                return self.send(200 if h['ok'] else 503,h)
            if method=='GET' and route in FILES:
                permitted=self.call(ASSET_ADMISSION_ROUTE,'GET').get('ok')
                if not permitted and route in (ASSETS['golden-final.css'],ASSETS['session.js']):
                    permitted=self.call(PASSWORD_FALLBACK_ROUTE,'GET').get('ok')
                if not permitted: return self.send(403,{'ok':False})
                typ='text/css; charset=utf-8' if route.endswith('.css') else 'application/javascript; charset=utf-8'
                return self.send(200,FILES[route].read_bytes(),typ)
            if method=='GET' and route in PAGES:
                d=self.call('/api/session','GET')
                if not d.get('ok'):
                    if self.call(PASSWORD_FALLBACK_ROUTE,'GET').get('ok'):
                        return self.send(200,LOGIN,'text/html; charset=utf-8')
                    return self.send(403,{'ok':False,'error':'Thiết bị WireGuard này không có quyền quản trị.'})
                brand=(HERE/'brand.txt').read_text().strip() if (HERE/'brand.txt').exists() else 'Golden VPN Max'
                s,n=page(PAGES[route],d,brand)
                return self.send(200,s,'text/html; charset=utf-8',nonce=n,cookie=d.get('token'))
            if method=='GET' and route=='/api/session':
                d=self.call(route,method); return self.send(200 if d.get('ok') else 401,{k:v for k,v in d.items() if k!='token'},cookie=d.get('token'))
            if method=='GET' and EXPORT_URL.fullmatch(route):
                d=self.call(route,method)
                if not d.get('ok'): return self.send(403,{'ok':False,'error':'Bản xuất hết hạn hoặc không có quyền.'})
                size=d.get('size'); filename=d.get('name',''); digest=d.get('sha256','')
                if type(size)!=int or not 1<=size<=33*1024*1024 or not re.fullmatch(r'\d{8}T\d{6}Z(?:-[a-f0-9]{8})?\.tar\.gz\.gvb',filename) or not re.fullmatch(r'[a-f0-9]{64}',digest): raise ValueError
                self.send_response(200); self.send_header('Content-Type','application/octet-stream'); self.send_header('Content-Length',str(size)); self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
                self.send_header('Cache-Control','no-store'); self.send_header('Pragma','no-cache'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Checksum-SHA256',digest)
                self.send_header('Connection','close'); self.close_connection=True; self.end_headers()
                try:
                    for offset in range(0,size,CHUNK):
                        item=self.call(route,'EXPORT_CHUNK',{'offset':offset})
                        if not item.get('ok'): break
                        data=base64.b64decode(item['base64'],validate=True)
                        if len(data)!=min(CHUNK,size-offset): break
                        self.wfile.write(data)
                except Exception: pass
                return
            if method=='GET' and (route in GETS or DOWNLOAD.fullmatch(route)):
                d=self.call(route,method)
                if d.get('ok') and DOWNLOAD.fullmatch(route):
                    match=DOWNLOAD.fullmatch(route); raw=base64.b64decode(d['base64'],validate=True)
                    return self.send(200,raw,'image/png' if match[2]=='png' else 'application/octet-stream',attachment=match[1]+'.conf' if match[2]=='conf' else None)
                return self.send(200 if d.get('ok') else 403,d)
            if method=='POST' and route in POSTS|{'/api/login'}:
                if self.headers_unique('Origin')!='http://'+host or self.headers_unique('Content-Type')!='application/json': return self.send(403,{'ok':False,'error':'Yêu cầu không hợp lệ.'})
                rawlen=self.headers_unique('Content-Length')
                if not re.fullmatch(r'[0-9]{1,5}',rawlen) or not 1<=int(rawlen)<=8192: raise ValueError
                b=json.loads(self.rfile.read(int(rawlen))); d=self.call(route,method,b)
                if d.get('ok') and route=='/api/login': return self.send(200,{'ok':True},cookie=d['token'])
                if d.get('ok') and route in ('/api/logout','/api/account/password'): return self.send(200,{'ok':True},cookie='')
                return self.send(200 if d.get('ok') else 403,d)
            return self.send(404,{'ok':False,'error':'Không có trang này.'})
        except (ValueError,TypeError,KeyError,AttributeError): self.send(400,{'ok':False,'error':'Yêu cầu không hợp lệ.'})
        except Exception:
            try: self.send(503,{'ok':False,'error':'Golden VPN chưa phản hồi. Thử lại sau.'})
            except Exception: pass
    def do_GET(self): self.handle_route('GET')
    def do_POST(self): self.handle_route('POST')
    def send_error(self,code,*a,**kw):
        try: self.send(code,{'ok':False,'error':'Yêu cầu không hợp lệ.'})
        except Exception: pass
class Server(ThreadingHTTPServer):
    daemon_threads=True; request_queue_size=8
    slots=threading.BoundedSemaphore(8)
    def process_request(self,request,address):
        if not self.slots.acquire(False): self.shutdown_request(request); return
        try: super().process_request(request,address)
        except BaseException: self.slots.release(); raise
    def process_request_thread(self,*a):
        try: super().process_request_thread(*a)
        finally: self.slots.release()
    def handle_error(self,*a): pass
if __name__=='__main__':
    if os.geteuid()==0: sys.exit('Dashboard từ chối chạy root.')
    Server((SERVER,8888),Handler).serve_forever()
