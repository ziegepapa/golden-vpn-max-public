#!/usr/bin/env python3
"""Actual WebKitGTK layout and DOM test, loopback synthetic API only, no VPS.
Run in an isolated graphical lab as described in MUSE_REVIEW.md.
No credentials, browser account, real endpoints or actual network/VPN changes.
"""
import ctypes as C,time,json,threading,ast,os,base64,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from qa_fixture import state,CSP
# Read exact approved runtime login and unchanged E5 assets from an extracted baseline.
BASE=Path(sys.argv[1])
OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
login=next(ast.literal_eval(n.value) for n in ast.parse((BASE/'web.py').read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='LOGIN' for t in n.targets))
flags={'role':'admin','health':'good','telegram':False}
posts=[]; requests=[]; request_events=[]
FIXED_EPOCH=1797537600 # 2026-12-17T20:00:00Z, only in controlled visual comparison
fixed=bool(os.environ.get('GOLDEN_REFERENCE_ONLY'))
def fixture():
    d=state()
    now=FIXED_EPOCH if fixed else int(time.time())
    if fixed:d.update(observed_at=now);d['intelligence']['sample_time']=now
    d['peers'][0].update(name='iPhone 16 Pro Max',endpoint_changed=True,endpoint='192.0.2.1:51820',can_trust=True,rx=1024,tx=2048)
    d['devices'][0]['name']='iPhone-16-Pro-Max'
    d['intelligence']['protection']='HOME+: mạng VPN và DNS; Internet khác đi trực tiếp. Handshake gần đây. Chưa xác minh đường Internet/DNS thực tế trên máy khách.'
    d['telegram_enabled']=flags['telegram']
    case=flags['health']
    if case=='stale': d['intelligence']['sample_time']-=181
    elif case=='incoherent':d['summary']['peers']+=1
    elif case=='fail':
        d['health']['ok']=False;d['intelligence'].update(status='FAIL',title='Unbound',reason='Kiểm tra DNS upstream chưa đạt.',action='Kiểm tra Unbound trước; không restart WireGuard.')
        d['intelligence']['details'][0].update(status='FAIL',title='Unbound')
    elif case=='check':
        d['intelligence'].update(status='CHECK',title='Backup nội bộ',reason='Chưa xác nhận đầy đủ bản sao.',action='Mở Recovery để kiểm tra.')
        d['intelligence']['details'][1]['status']='CHECK'
    elif case=='device':
        d['intelligence'].update(title='Kiểm tra thiết bị',action='Bật profile cần thử, mở Dashboard rồi kiểm tra lại.')
    return d
def response(path):
    now=FIXED_EPOCH if fixed else int(time.time())
    if path=='/api/system/info' and flags.get('delay_resources'): time.sleep(1.2)
    if path=='/api/state':return fixture()
    if path=='/api/account/list': return dict(ok=True,accounts=[dict(username='admin',role='admin',disabled=False,sessions=1),dict(username='viewer',role='viewer',disabled=False,sessions=1)])
    if path=='/api/vpnmax/dashboard/status':return dict(ok=True,observed_at=now,backups=['20261216T210000Z.tar.gz','20261215T210000Z.tar.gz'],backup_health=dict(status='PASS',evidence='Manifest đã xác minh'))
    if path=='/api/system/info':return dict(ok=True,sample_time=now,cpu=dict(percent=12),ram=dict(percent=28,used='280 MiB',total='1 GiB'),disk=dict(percent=21),swap=dict(percent=0),lines=['Fixture kỹ thuật'],data=dict(status='PASS',version='1.4',month_key='2026-12',month_basis='UTC',month='1.234 GiB',all='9.876 GiB',since=now-3600,sample_time=now,gaps=0))
    if path=='/api/e5/state':
        d=fixture()['intelligence'];return dict(ok=True,fresh=True,dashboard=dict(local_ok=True),**d)
    return dict(ok=False)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,data,typ='application/json',code=200):
        if isinstance(data,dict):data=json.dumps(data,ensure_ascii=False).encode()
        elif isinstance(data,str):data=data.encode()
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',CSP);self.end_headers();self.wfile.write(data)
    def do_GET(self):
        p=urlsplit(self.path).path;requests.append(p);request_events.append((p,time.monotonic()))
        if p=='/login':return self.send(login,'text/html; charset=utf-8')
        if p=='/static/qa-errors.js':
            clock=("class FrozenVisualDate extends Date {constructor(...a){super(...(a.length?a:["+str(FIXED_EPOCH*1000)+"]));}static now(){return "+str(FIXED_EPOCH*1000)+";}};window.Date=FrozenVisualDate;" if fixed else "")
            monitor="""window.__qaErrors=[];addEventListener("error",e=>__qaErrors.push(String(e.message)));addEventListener("unhandledrejection",e=>__qaErrors.push(String(e.reason)));
            new MutationObserver(()=>{if(!window.__qaVerdict&&document.querySelector(".intel-heading h3")?.textContent==="Hệ thống hoạt động tốt"){
              const mark=window.__qaVerdict={dom:performance.now()};
              requestAnimationFrame(()=>requestAnimationFrame(()=>{mark.paintProxy=performance.now();}));
            }}).observe(document.documentElement,{childList:true,subtree:true});"""
            return self.send(clock+monitor,'application/javascript')
        if p in ('/','/devices','/static/e5.html'):
            src='static/e5.html' if p.startswith('/static/') else 'templates/lts.html' if p=='/' else 'templates/device_manager_final.html'
            data=(BASE/src).read_text()
            role=flags['role'];auth=flags.get('auth_method','password'); assert auth in ('password','wireguard')
            head=f'<meta name="golden-role" content="{role}"><meta name="golden-auth" content="{auth}"><meta name="golden-csrf" content="synthetic"><script src="/static/qa-errors.js"></script><script src="/static/session.js"></script><style>body[data-golden-role="viewer"] [data-admin-only]{{display:none!important}}</style>'
            data=data.replace('<link rel="stylesheet"',head+'<link rel="stylesheet"',1).replace('<body>',f'<body data-golden-role="{role}">',1)
            return self.send(data,'text/html; charset=utf-8')
        if p.startswith('/static/') and '/' not in p[8:]:
            name=p[1:];f=BASE/name
            if f.is_file():return self.send(f.read_bytes(),{'.css':'text/css','.js':'application/javascript','.svg':'image/svg+xml','.webp':'image/webp','.png':'image/png','.woff2':'font/woff2'}.get(f.suffix,'application/octet-stream'))
        if p.startswith('/api/'):
            if p=='/api/state' and flags.get('delay_initial'):time.sleep(2.4)
            if p=='/api/state' and flags['health']=='offline':return self.send(dict(ok=False),code=503)
            if p=='/api/system/info' and flags.get('empty_metrics'):return self.send(dict(ok=False),code=503)
            return self.send(response(p))
        if p.startswith('/client/') and p.endswith('.png'):return self.send(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aA3sAAAAASUVORK5CYII='),'image/png')
        return self.send(dict(ok=False),code=403)
    def do_POST(self):
        path=urlsplit(self.path).path
        b=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        posts.append((path,b,self.headers.get('X-Golden-CSRF')))
        if path=='/api/login':return self.send(dict(ok=True))
        if flags['role']!='admin' or self.headers.get('X-Golden-CSRF')!='synthetic':return self.send(dict(ok=False),code=403)
        if path=='/api/client/create':result=dict(name=b['name'])
        elif path=='/api/client/config':result=dict(conf_url='/client/'+b['name']+'.conf',qr_url='/client/'+b['name']+'.png')
        elif path=='/api/backup/export':result=dict(url='/backup-export/'+'a'*32+'.gvb',id='a'*32,name='fixture.gvb',sha256='b'*64)
        elif path=='/api/backup/rehearsal-encrypted':result=dict(rehearsal='ISOLATED_FILES_ONLY')
        elif path=='/api/vpnmax/dashboard/run':result=dict(diagnostic_only=True,checks=[dict(name='Unbound',status='PASS',proposal='Không cần sửa.')],manifest=True,rehearsal='ISOLATED_FILES_ONLY')
        else:result={}
        self.send(dict(ok=True,result=result))
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
HOST='http://127.0.0.1:'+str(server.server_port)
P=C.c_void_p
gtk=C.CDLL('libgtk-3.so.0');web=C.CDLL('libwebkit2gtk-4.1.so.0');glib=C.CDLL('libglib-2.0.so.0');jsc=C.CDLL('libjavascriptcoregtk-4.1.so.0');gdk=C.CDLL('libgdk-3.so.0');pix=C.CDLL('libgdk_pixbuf-2.0.so.0');obj=C.CDLL('libgobject-2.0.so.0')
def f(lib,n,r,args):
    fn=getattr(lib,n);fn.restype=r;fn.argtypes=args;return fn
assert f(gtk,'gtk_init_check',C.c_int,[P,P])(None,None)
win=f(gtk,'gtk_window_new',P,[C.c_int])(0)
f(gtk,'gtk_window_set_decorated',None,[P,C.c_int])(win,0)
f(gtk,'gtk_window_set_default_size',None,[P,C.c_int,C.c_int])(win,390,844)
f(gtk,'gtk_window_move',None,[P,C.c_int,C.c_int])(win,0,0)
context=f(web,'webkit_web_context_new_ephemeral',P,[])()
v=f(web,'webkit_web_view_new_with_context',P,[P])(context)
box=f(gtk,'gtk_box_new',P,[C.c_int,C.c_int])(1,0)
f(gtk,'gtk_container_add',None,[P,P])(win,box)
def chrome(text,name,height):
    l=f(gtk,'gtk_label_new',P,[C.c_char_p])(text.encode())
    f(gtk,'gtk_widget_set_name',None,[P,C.c_char_p])(l,name.encode())
    f(gtk,'gtk_widget_set_size_request',None,[P,C.c_int,C.c_int])(l,-1,height)
    return l
top=chrome("19:11                                      ▴▴  ◉  87%","sim-status",31)
bottom=chrome("‹       vpn.fixture        ↻      ▢      \n━━━━━","sim-toolbar",68)
pack=f(gtk,'gtk_box_pack_start',None,[P,P,C.c_int,C.c_int,C.c_uint])
pack(box,top,0,0,0);pack(box,v,1,1,0);pack(box,bottom,0,0,0)
provider=f(gtk,'gtk_css_provider_new',P,[])()
style=b"#sim-status,#sim-toolbar {background:#17191e;color:#e8e9ed;font-family:sans-serif;font-size:13px;font-weight:500;} #sim-toolbar{border-top:1px solid #474950;font-size:16px;}"
f(gtk,'gtk_css_provider_load_from_data',C.c_int,[P,C.c_char_p,C.c_long,P])(provider,style,-1,None)
screen=f(gdk,'gdk_screen_get_default',P,[])()
f(gtk,'gtk_style_context_add_provider_for_screen',None,[P,P,C.c_uint])(screen,provider,600)

f(gtk,'gtk_widget_show_all',None,[P])(win)
iterate=f(glib,'g_main_context_iteration',C.c_int,[P,C.c_int])
def wait(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        while iterate(None,0):pass
        time.sleep(.005)
CB=C.CFUNCTYPE(None,P,P,P)
def js(code,timeout=12):
    result=[]
    @CB
    def cb(source,r,data):
        err=P()
        val=f(web,'webkit_web_view_evaluate_javascript_finish',P,[P,P,C.POINTER(P)])(source,r,C.byref(err))
        if val:
            raw=f(jsc,'jsc_value_to_string',P,[P])(val);result.append(C.string_at(raw).decode());f(glib,'g_free',None,[P])(raw);f(obj,'g_object_unref',None,[P])(val)
        else:result.append(None)
    expr=('JSON.stringify((()=>{'+code+'})())').encode()
    f(web,'webkit_web_view_evaluate_javascript',None,[P,C.c_char_p,C.c_long,C.c_char_p,C.c_char_p,P,CB,P])(v,expr,-1,None,None,None,cb,None)
    end=time.monotonic()+timeout
    while not result and time.monotonic()<end:wait(.02)
    assert result and result[0] is not None,('JS evaluate error',code)
    if result[0]=='undefined':return None
    return json.loads(result[0])
def until(code,timeout=24):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            if js('return !!('+code+');'):return
        except (ValueError,AssertionError):pass
        wait(.03)
    raise AssertionError(('timeout',code))
def goto(path='/'):
    f(web,'webkit_web_view_load_uri',None,[P,C.c_char_p])(v,(HOST+path).encode())
    wait(.2)
    until('document.readyState==="complete"')
    wait(.15)
x11=C.CDLL('libX11.so.6');xtst=C.CDLL('libXtst.so.6')
xdisplay=f(x11,'XOpenDisplay',P,[C.c_char_p])(None)
assert xdisplay, "WebKitGTK QA requires an X11 display"
def click(sel, minimum=43.5):
    q=json.dumps(sel)
    wait(.16) # Let the current WebKit hit-test surface settle after navigation or viewport changes.
    # First check the actual topmost control at its center. Scroll only when needed.
    r=js('const e=document.querySelector('+q+'); if(!e)return null;'
        'let b=e.getBoundingClientRect();'
        'let hit=()=>e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));'
        'if(!hit()){e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"});b=e.getBoundingClientRect();}'
        'window.__qaClick=null; window.__qaMouse=null;window.addEventListener(\"pointerdown\", ev => {window.__qaMouse=[ev.clientX,ev.clientY,ev.target.tagName,ev.target.id,ev.target.className,document.elementFromPoint(ev.clientX,ev.clientY)?.outerHTML?.slice(0,100)];}, {capture:true,once:true});'
        'window.addEventListener("click", ev => {window.__qaClick={trusted:ev.isTrusted,target:!!ev.target.closest?.('+q+')};window.__qaClickNode=ev.target.outerHTML?.slice(0,150);}, {capture:true,once:true});'
        'return {x:b.x+b.width/2,y:b.y+b.height/2,w:b.width,h:b.height,hit:hit()};')
    assert r and r['hit'] and r['h']>=minimum,(sel,r)
    x=C.c_int();y=C.c_int();ox=C.c_int();oy=C.c_int()
    assert f(gtk,'gtk_widget_translate_coordinates',C.c_int,[P,P,C.c_int,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int)])(v,win,0,0,C.byref(x),C.byref(y))
    w=f(gtk,'gtk_widget_get_window',P,[P])(win)
    f(gdk,'gdk_window_get_origin',C.c_int,[P,C.POINTER(C.c_int),C.POINTER(C.c_int)])(w,C.byref(ox),C.byref(oy))
    assert f(xtst,'XTestFakeMotionEvent',C.c_int,[P,C.c_int,C.c_int,C.c_int,C.c_ulong])(xdisplay,-1,round(ox.value+x.value+r['x']),round(oy.value+y.value+r['y']),0)
    f(x11,'XFlush',C.c_int,[P])(xdisplay);wait(.035)
    event=f(xtst,'XTestFakeButtonEvent',C.c_int,[P,C.c_uint,C.c_int,C.c_ulong])
    assert event(xdisplay,1,1,0)
    f(x11,'XFlush',C.c_int,[P])(xdisplay);wait(.055)
    assert event(xdisplay,1,0,0)
    f(x11,'XFlush',C.c_int,[P])(xdisplay)
    until("window.__qaClick !== null", timeout=5)
    click_result=js('return [window.__qaClick,window.__qaMouse,window.__qaClickNode,innerWidth,innerHeight,devicePixelRatio];')
    assert click_result[0]=={'trusted':True,'target':True},(sel,click_result,r,(ox.value,oy.value),(x.value,y.value))
    return r
def screenshot(name):
    """Snapshot the explicit WebKit viewport; exclude native chrome bands."""
    from PIL import Image
    p=OUT/(name+'.png'); raw=OUT/(name+'-native.tmp.png'); camera=OUT/(name+'-web.tmp.png')
    window=f(gtk,'gtk_widget_get_window',P,[P])(win)
    whole_w=f(gtk,'gtk_widget_get_allocated_width',C.c_int,[P])(win);whole_h=f(gtk,'gtk_widget_get_allocated_height',C.c_int,[P])(win)
    x=C.c_int();y=C.c_int()
    assert f(gtk,'gtk_widget_translate_coordinates',C.c_int,[P,P,C.c_int,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int)])(v,win,0,0,C.byref(x),C.byref(y))
    w=f(gtk,'gtk_widget_get_allocated_width',C.c_int,[P])(v);h=f(gtk,'gtk_widget_get_allocated_height',C.c_int,[P])(v)
    until('!document.body.classList.contains("first-paint")')
    key='capture-'+name
    js('window.__qaCapture=null;requestAnimationFrame(()=>requestAnimationFrame(()=>{window.__qaCapture='+json.dumps(key)+';}));return true;')
    until('window.__qaCapture==='+json.dumps(key),timeout=8)
    cairo=C.CDLL('libcairo.so.2')
    result=[]
    @CB
    def captured(source,r,data):
        err=P()
        surface=f(web,'webkit_web_view_get_snapshot_finish',P,[P,P,C.POINTER(P)])(source,r,C.byref(err))
        if not surface:
            if err:f(glib,'g_error_free',None,[P])(err)
            result.append(False)
            return
        status=f(cairo,'cairo_surface_write_to_png',C.c_int,[P,C.c_char_p])(surface,os.fsencode(camera))
        f(cairo,'cairo_surface_destroy',None,[P])(surface);result.append(status==0)
    f(web,'webkit_web_view_get_snapshot',None,[P,C.c_int,C.c_int,P,CB,P])(v,0,0,None,captured,None)
    stop=time.monotonic()+8
    while not result and time.monotonic()<stop:wait(.08)
    assert result and result[0],('capture of current WebKit surface failed',name)
    snap=f(gdk,'gdk_pixbuf_get_from_window',P,[P,C.c_int,C.c_int,C.c_int,C.c_int])(window,0,0,whole_w,whole_h)
    assert snap
    err=P()
    assert f(pix,'gdk_pixbuf_savev',C.c_int,[P,C.c_char_p,C.c_char_p,P,P,C.POINTER(P)])(snap,os.fsencode(raw),b'png',None,None,C.byref(err))
    f(obj,'g_object_unref',None,[P])(snap)
    chromed=Image.open(raw).convert('RGB');content=Image.open(camera).convert('RGB')
    assert content.size==(w,h),('native viewport capture dimensions',name,content.size,(w,h))
    camera.replace(p)  # Raw viewport only, no simulated toolbar painted on image.
    raw.unlink()
    assert p.stat().st_size>=10000,('blank capture',name,p.stat().st_size)

def bottom_bar(pixels):
    label='‹       vpn.fixture        ↻      ▢      \n━━━━━' if pixels>30 else 'vpn.fixture'
    f(gtk,'gtk_label_set_text',None,[P,C.c_char_p])(bottom,label.encode())
    f(gtk,'gtk_widget_set_size_request',None,[P,C.c_int,C.c_int])(bottom,-1,pixels);wait(.28)
    actual=f(gtk,'gtk_widget_get_allocated_height',C.c_int,[P])(v)
    until(f'document.querySelector(".dock") && innerHeight==={actual} && Math.abs(document.querySelector("#dashboardApp").getBoundingClientRect().height-visualViewport.height)<2')
    wait(.25)
# All network requests served by an isolated loopback fixture; XTest drives
# actual Linux WebKitGTK pointer events. This is not iPhone Safari evidence.
ROUTES=('overview','vpn','server','settings','profile')
CHILDREN={'vpn':['devices','create','security','archive'],'server':['agent','audit','recovery','telegram','e5']}
NAMES={'overview':'Tổng quan','vpn':'VPN','server':'Máy chủ','settings':'Cài đặt','profile':'Hồ sơ'}
NAV='.dock [data-view="{name}"]'
THEMES=('premium','jade','glass')
HEALTHY='document.querySelector(".intel-heading h3")?.textContent==="Hệ thống hoạt động tốt"'
if os.environ.get('GOLDEN_COLD')=='1':
    f(gtk,'gtk_window_resize',None,[P,C.c_int,C.c_int])(win,430,932);wait(.2)
    start=time.monotonic();goto();until(HEALTHY)
    print(f'Cold fixture navigation to confirmed verdict: {time.monotonic()-start:.3f}s, fresh Linux WebKitGTK',flush=True)
    print('Loopback request arrival from navigation command:',[(name,round(next(t for path,t in request_events if path==name)-start,3)) for name in ('/','/static/golden-final.js','/api/state') if name in requests],flush=True)
    print('In-page timing (ms after navigationStart, browser paint scheduling proxy only):',js('const nav=performance.getEntriesByType("navigation")[0];return {verdict:window.__qaVerdict||null, observed:performance.now(), load:nav?.loadEventEnd||null};'),flush=True)
    until('window.__qaVerdict?.paintProxy && !document.body.classList.contains("first-paint") && document.querySelectorAll("[data-metric]").length===6 && document.querySelectorAll(".dock button").length===5')
    js('window.__finished=false;requestAnimationFrame(()=>requestAnimationFrame(()=>{window.__finished=true})); return true;')
    until('window.__finished && [...document.querySelectorAll(".dock button")].every(e=>{let r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))})')
    print("Complete decision, two frames, 6 values, 5 buttons and effects enabled (wall seconds):",round(time.monotonic()-start,3),flush=True)
    print("One state read:", requests.count("/api/state"),flush=True)
    print("Renderer environment:",os.getenv("WEBKIT_DISABLE_DMABUF_RENDERER"),os.getenv("LP_NUM_THREADS"),flush=True)
    sys.exit(0)

def j(v):
    return json.dumps(v,ensure_ascii=False)

def nav(name):
    click(NAV.format(name=name))
    until(f'document.querySelector(".dock [aria-current=page]")?.dataset.view==={j(name)} && document.querySelector("#dashboardApp").dataset.route==={j(name)}')
    wait(.06)

def geometry():
    return js('''
      const s=document.querySelector("#shellScroll"),d=document.querySelector(".dock"),v=window.visualViewport,m=document.querySelector("#mainView");
      const a=s.getBoundingClientRect(),b=d.getBoundingClientRect();
      let active=[...d.querySelectorAll("button.active,[aria-current=page]")].map(e=>e.dataset.view);
      let hits=[...d.querySelectorAll("button,a")].map(e=>{const r=e.getBoundingClientRect();return [e.dataset.view,r.height,r.width,e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))]});
      let overlays=[...document.querySelectorAll("dialog[open],.modal.show,.system-modal.show,#menu:not(.hide)")].filter(e=>e.getClientRects().length).length;
      const out={active,hits,overlays,width:innerWidth,sw:document.documentElement.scrollWidth,a:a.bottom,b:b.top,dockEnd:b.bottom,vpEnd:v.height+v.offsetTop,
      white:m.innerText.trim().length===0,scrollStart:s.scrollTop};
      s.scrollTop=s.scrollHeight;
      const end=m.lastElementChild?.getBoundingClientRect().bottom;
      out.scrollEnd=s.scrollTop;out.end=end ?? null;return out;
    ''')

def layout(route,theme,role,bar):
    x=geometry();label=(route,theme,role,bar)
    assert x['active']==[route],(label,'exactly one active',x)
    assert len(x['hits'])==5 and all(v[1]>=43.5 and v[2]>=43.5 and v[3] for v in x['hits']),(label,'dock click targets',x)
    assert x['width']+1>=x['sw'] and x['a']<=x['b']+1 and x['dockEnd']<=x['vpEnd']+1,(label,'scroll/dock/viewport',x)
    assert x['end'] is None or x['end']<=x['a']+1,(label,'last content obscured',x)
    assert x['overlays']==0 and not x['white'],(label,'overlay or blank',x)
    js('document.querySelector("#shellScroll").scrollTop=0;return true;')
    return x

def verify_content(route,role):
    errors=js('return window.__qaErrors||[];')
    assert not errors,('frontend error',route,role,errors)
    if role=='viewer':
        assert js('return [...document.querySelectorAll("[data-admin-only]")].every(e=>!e.getClientRects().length);')
    if route in ('settings','profile'):
        assert not js('return document.querySelector("#refreshBtn").getClientRects().length;')
    text=js('return (document.querySelector("#mainView").innerText+" "+document.querySelector("#viewTitle")?.innerText);')
    if route=='overview':
        assert 'Máy chủ Frankfurt' in text and 'Internet/DNS' in text,text
        expected={'peer-download':'4 KiB','peer-upload':'2 KiB','handshake-age':'1 phút','peer-total':'6 KiB','live-devices':'1','high-risk':'0'}
        got=js('return Object.fromEntries([...document.querySelectorAll("[data-metric]")].map(e=>[e.dataset.metric,e.textContent.trim()]));')
        assert got==expected,('metrics',got)
    if route=='vpn':
        assert all(w in text for w in ('HOME+','Full Tunnel')),text
        got=js('return ["vpnFlatLive","vpnFlatRisk"].map(id=>document.getElementById(id)?.textContent.trim());')
        assert got==['1','0'],('vpn data',got)
    if route=='server':
        until('document.querySelector("#mainView").innerText.includes("12%")')
        text=js('return document.querySelector("#mainView").innerText;')
        assert all(w in text for w in ('CPU','RAM','Agent','Nhật ký','Telegram','Backup','Chẩn đoán')),text
        got=js('return ["serverFlatCPU","serverFlatRAM","serverFlatDisk"].map(id=>document.getElementById(id)?.textContent.trim());')
        assert got==['12%','28%','21%'],('server resource data',got)
    if route=='settings':
        assert all(w in text for w in ('Premium','Jade','Glass')),text
    if route=='profile':
        assert 'Đăng xuất' in text,text
        assert ('Đổi mật khẩu' in text)==(role=='admin'),text
        assert ('Thêm người chỉ xem' in text)==(role=='admin'),text
        assert ('Tài khoản hiện có' in text)==(role=='admin'),text
        assert ('Phiên đăng nhập' in text)==(role=='admin'),text

def set_theme(t):
    nav('settings');click('[data-theme='+j(t)+']')
    assert js('return localStorage.getItem("golden_final_theme");')==t

def choose_city():
    nav('settings')
    sel='#settingsCity'
    exists=js(f'return document.querySelector({j(sel)})?.size!==undefined;')
    assert exists,sel
    # Native SELECT is browser-UI-private; dispatch value change, not desktop option mouse clicks.
    city=js(f'const e=document.querySelector({j(sel)});const p=[...e.options].find(o=>/hanoi|hà nội/i.test(o.textContent+o.value));e.value=p.value;e.dispatchEvent(new Event("change",{{bubbles:true}}));return [p.value,p.textContent];')
    nav('overview')
    assert 'Hà Nội' in js('return document.querySelector(".berlin-card").innerText;'),city
    nav('settings')
    assert js(f'return document.querySelector({j(sel)}).value;')==city[0]
    js(f'const e=document.querySelector({j(sel)});e.value="berlin";e.dispatchEvent(new Event("change",{{bubbles:true}}));return e.value;')
    nav('overview')
    assert 'Berlin' in js('return document.querySelector(".berlin-card").innerText;')
    ds=js('return ["2026-03-29T00:59:00Z","2026-03-29T01:00:00Z","2026-10-25T00:59:00Z","2026-10-25T01:00:00Z"].map(t=>{const z=GoldenCityClock.snapshot("berlin",Date.parse(t));return [z.time.slice(0,5),z.timeZoneLabel];});')
    assert ds==[['01:59','CET'],['03:00','CEST'],['02:59','CEST'],['02:00','CET']],ds
    print('PASS settings city chooser, Overview clock, both CET/CEST transitions',flush=True)

def child(owner,name):
    sel=f'#mainView [data-view="{name}"]'
    if not js(f'return [...document.querySelectorAll({j(sel)})].some(e=>e.getClientRects().length);'):return False
    click(sel);until(f'document.querySelector(".dock [aria-current=page]")?.dataset.view==={j(owner)} && document.querySelector("#dashboardApp").dataset.route==={j(name)}')
    back=js('return [...document.querySelectorAll("#routeBack button,#routeBack a,#mainView button,#mainView a,.main-head button,.main-head a")].some(e=>e.textContent.includes("Quay lại")&&e.getClientRects().length);')
    assert back,(owner,name,'visible back link')
    return True

def native_point(px,py):
    x=C.c_int();y=C.c_int();ox=C.c_int();oy=C.c_int()
    assert f(gtk,'gtk_widget_translate_coordinates',C.c_int,[P,P,C.c_int,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int)])(v,win,0,0,C.byref(x),C.byref(y))
    w=f(gtk,'gtk_widget_get_window',P,[P])(win)
    f(gdk,'gdk_window_get_origin',C.c_int,[P,C.POINTER(C.c_int),C.POINTER(C.c_int)])(w,C.byref(ox),C.byref(oy))
    assert f(xtst,'XTestFakeMotionEvent',C.c_int,[P,C.c_int,C.c_int,C.c_int,C.c_ulong])(xdisplay,-1,round(ox.value+x.value+px),round(oy.value+y.value+py),0)
    event=f(xtst,'XTestFakeButtonEvent',C.c_int,[P,C.c_uint,C.c_int,C.c_ulong])
    f(x11,'XFlush',C.c_int,[P])(xdisplay);wait(.06)
    assert event(xdisplay,1,1,0);f(x11,'XFlush',C.c_int,[P])(xdisplay);wait(.06)
    assert event(xdisplay,1,0,0);f(x11,'XFlush',C.c_int,[P])(xdisplay);wait(.08)

def outside_dialog():
    assert js('return !!document.querySelector("dialog[open],.modal.show");')
    box=js('const d=document.querySelector("dialog[open],.modal.show .modal-card");const r=d.getBoundingClientRect();return [r.left,r.top,innerHeight];')
    assert box[0]>2 or box[1]>2,('no available backdrop',box)
    px,py=(1,box[2]/2) if box[0]>2 else (12,1)
    native_point(px,py)

def history_check():
    nav('profile')
    for name in ('overview','server','vpn','settings'):
        nav(name)
    for name in ('vpn','server','overview'):
        js('history.back();return true;')
        until(f'document.querySelector("#dashboardApp").dataset.route==={j(name)}')
        assert js('return document.querySelector(".dock [aria-current=page]").dataset.view;')==name
    for name in ('server','vpn','settings'):
        js('history.forward();return true;')
        until(f'document.querySelector("#dashboardApp").dataset.route==={j(name)}')
    nav('server')
    assert child('server','audit')
    js('history.back();return true;');until('document.querySelector("#dashboardApp").dataset.route==="server"')
    print('PASS history Back/Forward across dock and server child',flush=True)

def label_click(label,scope="#mainView",target="button"):
    made=js(f'const e=[...document.querySelectorAll({j(scope+" "+target)})].find(e=>e.getClientRects().length&&e.textContent.trim().startsWith({j(label)}));if(!e)return null;e.dataset.qaTest="selected-label";return e.outerHTML;')
    assert made,(label,scope,js(f'return document.querySelector({j(scope)})?.innerText;'))
    click('[data-qa-test="selected-label"]')
    js('document.querySelector("[data-qa-test=selected-label]")?.removeAttribute("data-qa-test");return true;')

def profile_dialogs(theme):
    nav('profile')
    for label in ('Đổi mật khẩu','Thêm người chỉ xem','Tài khoản hiện có','Phiên đăng nhập'):
        label_click(label)
        sel='dialog[open]:last-of-type'
        until(f'document.querySelector({j(sel)})')
        if label=='Đổi mật khẩu':
            screenshot(f'dialog-password-{theme}')
            outside_dialog();until('!document.querySelector("dialog[open],.modal.show")')
            label_click(label);until('document.querySelector("dialog[open],.modal.show")')
        if label=='Tài khoản hiện có':
            until('[...document.querySelectorAll("dialog[open] button")].some(e=>e.textContent.includes("Khóa tài khoản"))')
            assert not js('return [...document.querySelectorAll("dialog[open] button")].some(e=>/Thu hồi/.test(e.textContent));')
            screenshot(f'dialog-accounts-{theme}')
        if label=='Phiên đăng nhập':
            until('[...document.querySelectorAll("dialog[open] button")].some(e=>/Thu hồi/.test(e.textContent))')
            assert not js('return [...document.querySelectorAll("dialog[open] button")].some(e=>/Khóa tài khoản|Xóa tài khoản|Đặt lại mật khẩu/.test(e.textContent));')
            label_click('Thu hồi','dialog[open]')
            until('document.querySelector("dialog[open] input[type=password]")')
            screenshot(f'dialog-revoke-{theme}')
            click('dialog[open] .session-dialog-back')
            until('!document.querySelector("dialog[open] input[type=password]")')
        if js('return !!document.querySelector("dialog[open],.modal.show");'):
            label_click('Quay lại','dialog[open]')
            until('!document.querySelector("dialog[open],.modal.show")')
    print('PASS Profile separate admin account/session lists, sensitive dialogs and explicit back/outside',theme,flush=True)

def health_routes():
    failures={'fail':'Hệ thống cần kiểm tra','check':'Hệ thống cần chú ý','stale':'Chưa xác minh hệ thống','incoherent':'Chưa xác minh hệ thống','offline':'Chưa xác minh hệ thống','device':'Hệ thống hoạt động tốt'}
    flags.update(role='admin',health='good')
    goto();until(HEALTHY)
    for theme in THEMES:
        set_theme(theme)
        for health,title in failures.items():
            flags['health']=health
            goto();until(f'document.querySelector(".intel-heading h3")?.textContent==={j(title)}')
            if health=='device':
                assert 'Kiểm tra thiết bị' in js('return document.querySelector(".demo-action").innerText;')
            else:
                assert 'Máy chủ ổn' not in js('return document.querySelector(".hero-chips").innerText;')
            layout('overview',theme,'admin',68)
            screenshot(f'reload-{health}-{theme}')
            print('PASS health', theme,health,flush=True)
        flags['health']='good'
        goto();until(HEALTHY)

def shortcuts():
    nav('overview')
    for s, route, top in (('.demo-device','devices','vpn'),('.demo-backup','recovery','server')):
        click(s)
        until(f'document.querySelector("#dashboardApp").dataset.route==={j(route)} && document.querySelector("#dashboardApp").dataset.page==={j(top)}')
        nav('overview')
    print('PASS Overview shortcuts route to VPN/Server owners',flush=True)

def server_dialogs(theme):
    nav('server')
    assert not js('return document.querySelector("#mainView [data-action=repair-safe]");')
    assert child('server','e5')
    click('#mainView [data-action="repair-safe"]')
    until('document.querySelector("#modal[open]")')
    assert js('return document.querySelector("#modalTitle").textContent.includes("Chẩn đoán");')
    screenshot(f'dialog-doctor-{theme}')
    outside_dialog();until('!document.querySelector("#modal[open]")')
    nav('server')
    assert child('server','recovery')
    until('document.querySelector("#backupList details summary")')
    click('#backupList details summary')
    click('#backupList details [data-export]')
    until('document.querySelector(".session-dialog[open]")')
    assert js('return [...document.querySelectorAll(".session-dialog[open] input")].every(e=>e.type==="password");')
    screenshot(f'dialog-export-{theme}')
    click('.session-dialog[open] .session-dialog-back')
    until('!document.querySelector(".session-dialog[open]")')
    nav('settings')
    flags['delay_resources']=True
    nav('server');nav('vpn');nav('settings')
    wait(1.3);flags['delay_resources']=False
    assert js('return document.querySelector("#dashboardApp").dataset.route==="settings"&&!document.querySelector("#systemBody,#modal[open]");')
    print('PASS Doctor result, backup export back, rapid tab switches with late server response',theme,flush=True)

def direct_routes(role):
    goto('/devices');until('document.querySelector("#dashboardApp").dataset.route==="devices"')
    assert js('return document.querySelector(".dock [aria-current=page]").dataset.view;')=='vpn'
    goto('/#server/audit');until('document.querySelector("#dashboardApp").dataset.route==="audit"')
    assert js('return document.querySelector(".dock [aria-current=page]").dataset.view;')=='server'
    if role=='viewer':
        goto('/#vpn/create');until('document.querySelector("#dashboardApp").dataset.route==="vpn"')
        assert not js('return document.querySelector("#mainView [data-view=create],#createForm");')
    goto('/');until(HEALTHY)
    print('PASS direct route, legacy devices route, viewer deep-link role gate',role,flush=True)

def startup_race():
    flags.update(role='admin',health='good',delay_initial=True)
    goto()
    assert js('return document.querySelector("#mainView").innerText.includes("Đang kiểm tra") && !document.querySelector(".demo-hero,[data-metric]");')
    nav('settings')
    wait(2.6)
    assert js('return document.querySelector("#dashboardApp").dataset.route==="settings"&&!!document.querySelector("#settingsCity")&&!document.querySelector(".demo-hero");')
    nav('overview');until(HEALTHY)
    flags.update(health='offline')
    goto()
    until('document.querySelector("#mainView").innerText.includes("Đang kiểm tra")')
    until('document.querySelector(".intel-heading h3")?.textContent==="Chưa xác minh hệ thống"')
    assert js('return !document.querySelector(".chip-dot.is-ok") && [...document.querySelectorAll("[data-metric]")].every(e=>e.textContent==="—");')
    print('PASS startup neutral before API, switching Settings before initial response, offline initial failure no green/no counters',flush=True)

def settings_and_refresh():
    flags.update(role='viewer',health='good')
    goto();until(HEALTHY)
    click('.overview-city-link')
    until('document.querySelector("#dashboardApp").dataset.route==="settings"')
    click('label:has(#settingsClearEdges)')
    assert js('return document.querySelector("#settingsClearEdges").checked && document.body.classList.contains("display-clear-edges") && localStorage.getItem("golden_display_clear_edges")==="1";')
    nav('overview')
    assert js('return document.body.classList.contains("display-clear-edges");')
    previous=requests.count('/api/state')
    click('#refreshBtn')
    until('!document.querySelector("#refreshBtn").disabled')
    assert requests.count('/api/state')>previous
    nav('settings')
    click('label:has(#settingsClearEdges)')
    assert js('return !document.querySelector("#settingsClearEdges").checked && !document.body.classList.contains("display-clear-edges");')
    nav('server')
    until('document.querySelector("#systemBody")?.innerText.includes("12%")')
    previous=requests.count('/api/system/info')
    sel=os.environ.get('GOLDEN_SERVER_REFRESH','[data-refresh-server]')
    click(sel)
    until(f'!document.querySelector({j(sel)}).disabled')
    assert requests.count('/api/system/info')>previous
    print('PASS viewer city shortcut, display toggle persisted, and header refresh requests correct data on Overview/Server',flush=True)

def resource_checks():
    flags.update(role='admin',health='good')
    goto();until(HEALTHY);nav('server')
    until('document.querySelector("#systemBody")?.dataset.serverValid==="true"')
    click('details:has(> #serverTechnicalBody) > summary')
    assert js('return document.querySelector("#serverTechnicalBody").getClientRects().length && document.querySelector("#serverTechnicalBody").innerText.includes("280 MiB")&&document.querySelector("#serverTechnicalBody").innerText.includes("1.234 GiB");')
    click('details:has(> #serverTechnicalBody) > summary')
    click('details:has(> #serverDnsBody) > summary')
    assert js('return document.querySelector("#serverDnsBody").getClientRects().length && document.querySelector("#serverDnsBody").innerText.includes("Chưa có");')
    click('details:has(> #serverDnsBody) > summary')
    flags['delay_resources']=True
    click('[data-refresh-server]')
    assert js('return document.querySelector("[data-refresh-server]").disabled && document.querySelector("#systemLiveText").textContent==="Số liệu mới từ máy chủ";')
    until('!document.querySelector("[data-refresh-server]").disabled')
    assert js('return document.querySelector("#systemBody").dataset.serverValid==="true";')
    flags.update(delay_resources=False,empty_metrics=True)
    click('[data-refresh-server]')
    until('!document.querySelector("[data-refresh-server]").disabled')
    assert js('return document.querySelector("#systemLiveText").textContent==="Chưa có số liệu mới" && [...document.querySelectorAll("#systemBody .flat-stat b")].every(e=>e.textContent==="—");')
    print('PASS Server expandable DNS/resources, usage/WAN facts, successful polling without false loading flicker, failure clears values',flush=True)

def reference_shots(kind):
    f(gtk,'gtk_window_resize',None,[P,C.c_int,C.c_int])(win,430,932);wait(.2)
    flags.update(role='admin',health='good')
    goto();until(HEALTHY)
    info={}
    if kind=="overview":
        for theme in THEMES:
            set_theme(theme);nav('overview');until(HEALTHY)
            info[theme]=geometry()
            js('document.querySelector("#shellScroll").scrollTop=0;return true;')
            screenshot(f'overview-{theme}')
    elif kind=="approved":
        flags.update(health='offline',empty_metrics=True)
        for route,theme in (('vpn','premium'),('server','jade'),('settings','glass'),('profile','premium')):
            goto();until('document.querySelector(".intel-heading h3")?.textContent==="Chưa xác minh hệ thống"')
            set_theme(theme);nav(route)
            if route=="server":until('document.querySelector("#systemBody")?.innerText.includes("—")')
            info[route]=geometry()
            js('document.querySelector("#shellScroll").scrollTop=0;return true;')
            info[route]['typography']=js('''const t=document.querySelector("#viewTitle"),h=document.querySelector(".main-head"),main=document.querySelector("#mainView"),dock=document.querySelector(".dock"),refresh=document.querySelector("[data-refresh-server]");const rect=e=>e&&[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height];return {titleSize:getComputedStyle(t).fontSize,titleBox:rect(t),heading:rect(h),body:rect(main),last:rect(main.lastElementChild),dock:rect(dock),refresh:rect(refresh),refreshIcon:rect(refresh?.querySelector("svg")),refreshLabel:rect(refresh?.querySelector("span"))};''')
            screenshot(f'{route}-{theme}')
    else: raise AssertionError(kind)
    (OUT/'visual-geometry.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print('PASS reference captures width 430, controlled fixed date, Linux mock only',kind,flush=True)
    assert not posts

def main():
    report=[]
    if fixed:
        reference_shots(os.environ['GOLDEN_REFERENCE_ONLY']);server.shutdown();return
    if os.environ.get('GOLDEN_STARTUP_ONLY')=='1':
        startup_race();assert not posts;server.shutdown();return
    if os.environ.get('GOLDEN_CONTROLS_ONLY')=='1':
        settings_and_refresh();assert not posts;server.shutdown();return
    if os.environ.get('GOLDEN_RESOURCE_ONLY')=='1':
        resource_checks();assert not posts;server.shutdown();return
    widths={'320':(320,640),'390':(390,844),'430':(430,932)}
    if os.environ.get('GOLDEN_STATES_ONLY')=='1':
        f(gtk,'gtk_window_resize',None,[P,C.c_int,C.c_int])(win,430,932);wait(.2)
        health_routes();assert not posts;server.shutdown();return
    for w,h in ([widths[os.environ['GOLDEN_WIDTH']]] if os.environ.get('GOLDEN_WIDTH') else widths.values()):
        f(gtk,'gtk_window_resize',None,[P,C.c_int,C.c_int])(win,w,h);wait(.24)
        for role in ('admin','viewer'):
            flags.update(role=role,health='good')
            goto();until(HEALTHY)
            if w==430:direct_routes(role)
            for theme in THEMES:
                set_theme(theme)
                for bar in (68,26):
                    bottom_bar(bar)
                    for route in ROUTES:
                        nav(route)
                        if route=='overview':until(HEALTHY)
                        verify_content(route,role)
                        row=layout(route,theme,role,bar)
                        report.append(dict(theme=theme,route=route,role=role,bar=bar,width=w,result='PASS',hits=row['hits']))
                        if w==430 and bar==68:screenshot(f'{route}-{role}-{theme}')
                        print('PASS dock/select/scroll',w,theme,role,bar,route,flush=True)
                if w==430 and role=='admin' and os.environ.get('GOLDEN_MAIN_ONLY')!='1':
                    bottom_bar(68)
                    for owner,children in CHILDREN.items():
                        for route in children:
                            nav(owner)
                            assert child(owner,route),(owner,route,'missing link')
                            layout(owner,theme,role,68)
                    profile_dialogs(theme)
                    server_dialogs(theme)
                    choose_city()
                    shortcuts()
                    history_check()
                assert not js('return document.querySelector("#themeQuick,.theme-quick")?.getClientRects().length;')
    assert all(p=='/api/vpnmax/dashboard/run' and b=={'action':'repair-safe'} and csrf=='synthetic' for p,b,csrf in posts),('unexpected fixture POST',[(p,csrf) for p,b,csrf in posts])
    print(f'Fixture POST count: {len(posts)}, expected synthetic Doctor diagnostics only.',flush=True)
    (OUT/'dock-results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    server.shutdown()
    print(f'PASS {len(report)} trusted pointer combinations, Linux WebKitGTK + simulated toolbar only. No iPhone, VPN, live credentials or external POST.',flush=True)

if __name__=='__main__':main()
