"""Fresh Linux WebKit snapshots and interaction checks on synthetic local state."""
import browser_r4 as b
from pathlib import Path
import json
b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,440,956)
b.wait(.35)
b.flags.update(role='admin',health='good')
b.goto();b.until(b.HEALTHY)
assert b.js("return document.querySelectorAll('.dock button').length===5")
info=[]
for theme in b.THEMES:
    b.set_theme(theme)
    for bar in (68,26):
        b.bottom_bar(bar)
        b.nav('overview')
        b.until(b.HEALTHY)
        b.verify_content("overview","admin")
        b.js("document.querySelector('#shellScroll').scrollTop=0;return true;")
        b.screenshot(f'top-{bar}-{theme}')
        g=b.js("""
        const s=document.querySelector('#shellScroll'),r=e=>e.getBoundingClientRect();
        s.scrollTop=s.scrollHeight;
        let d=r(document.querySelector('.dock')),a=r(s),p=r(document.querySelector('.demo-device')),q=r(document.querySelector('.demo-backup')),last=r(document.querySelector('#mainView').lastElementChild);
        const sizes=Object.fromEntries(['.brand-lockup h1','.demo-hero h3','#overviewClock','.demo-metric>span','.dock b'].map(k=>[k,getComputedStyle(document.querySelector(k)).fontSize]));
        const body=document.querySelector('#mainView').innerText;
        return {width:innerWidth,height:innerHeight,sizes,top:a.top,bottom:a.bottom,dock:d.top,dockEnd:d.bottom,last:last.bottom,device:[p.top,p.bottom],backup:[q.top,q.bottom],berlin:body.split('Berlin').length-1,frankfurt:body.split('Frankfurt').length-1,hero:document.querySelector('.hero-chips').innerText};
        """)
        assert g['berlin']==g['frankfurt']==1 and all(t in g['hero'] for t in ('Máy chủ ổn','WireGuard sẵn sàng','Backup đạt')),g
        assert g['last']<=g['bottom']+1<=g['dock']+2 and g['dockEnd']<=g['height']+1,g
        for key in ('device','backup'):assert g['top']<=g[key][0]<g[key][1]<=g['dock']+1,g
        info.append(dict(theme=theme,bar=bar,**g))
        b.screenshot(f'end-{bar}-{theme}')
        print('PASS 440px top/end, both cards clear of dock, place labels, all 3 chips',theme,bar,flush=True)
    b.nav('vpn'); assert b.child('vpn','devices')
    b.click('[data-dmc-view=online]')
    b.until('document.querySelectorAll(".device-row").length===1 && document.querySelector(".device-row").innerText.includes("iPhone")')
    b.click('[data-dmc-view=all]');b.until('document.querySelectorAll(".device-row").length===2')
    print("PASS LIVE only + all",theme,flush=True)
    b.bottom_bar(68)
    for owner,children in b.CHILDREN.items():
        for name in children:
            b.nav(owner); assert b.child(owner,name)
            if name=='recovery':b.until('document.querySelector("#backupList details summary")')
            if name=='e5':b.until('document.querySelector("#sectionE5Body")?.textContent.includes("đạt")')
            b.layout(owner,theme,'admin',68)
            b.screenshot(f'screen-{name}-{theme}')
            print('PASS child',theme,name,flush=True)
    b.nav("overview")
    b.goto('/login');b.until('document.querySelector("#loginForm button:not(:disabled)")')
    b.screenshot(f'login-{theme}')
    b.goto();b.until(b.HEALTHY)
assert not b.posts
(b.OUT/'geometry.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
b.server.shutdown()
