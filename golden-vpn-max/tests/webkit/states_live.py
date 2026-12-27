"""One real page, server-side fixture updates, native header refresh, raw PNGs."""
import browser_r4 as b
b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,430,932)
b.wait(.35)
b.flags.update(role='admin',health='good')
b.goto();b.until(b.HEALTHY)
cases={'fail':'Hệ thống cần kiểm tra','check':'Hệ thống cần chú ý','stale':'Chưa xác minh hệ thống','incoherent':'Chưa xác minh hệ thống','offline':'Chưa xác minh hệ thống','device':'Hệ thống hoạt động tốt'}
for theme in b.THEMES:
    b.set_theme(theme);b.nav('overview')
    for case,label in cases.items():
        b.flags['health']=case
        n=b.requests.count('/api/state')
        b.click('#refreshBtn')
        b.until('!document.querySelector("#refreshBtn").disabled')
        b.until(f'document.querySelector(".intel-heading h3")?.textContent==={b.j(label)}')
        assert b.requests.count('/api/state')>n
        x=b.js('''return {chips:document.querySelector(".hero-chips").innerText,next:document.querySelector(".demo-action").innerText,theme:document.querySelector("#themeMark").textContent,metrics:[...document.querySelectorAll("[data-metric]")].map(e=>e.innerText),errors:window.__qaErrors}''')
        assert not x['errors'] and x['theme'].lower()==theme,x
        if case=='device':assert 'Kiểm tra thiết bị' in x['next'],x
        else:assert 'Máy chủ ổn' not in x['chips'],x
        if case in ('offline','incoherent'):assert x['metrics']==['—']*6,x
        b.layout('overview',theme,'admin',68)
        b.screenshot(f'overview-{case}-{theme}')
        print('PASS refresh and verdict',theme,case,label,flush=True)
    b.flags['health']='good';b.click('#refreshBtn');b.until(b.HEALTHY)
assert not b.posts
b.server.shutdown()
