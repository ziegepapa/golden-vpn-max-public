"""Additional native viewer route and admin confirmation smoke; loopback only."""
import browser_r4 as b
from pathlib import Path
import json
b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,430,932)
b.wait(.25)
b.flags.update(role='viewer',health='good')
b.goto();b.until(b.HEALTHY)
count=0
for theme in b.THEMES:
    b.set_theme(theme)
    for owner,names in {'vpn':['devices','security','archive'],'server':['agent','audit','recovery','telegram','e5']}.items():
        for name in names:
            b.nav(owner);assert b.child(owner,name),(theme,owner,name)
            if name=='recovery':b.until('document.querySelector("#backupList details summary")')
            if name=='e5':b.until('document.querySelector("#sectionE5Body")?.textContent.includes("đạt")')
            b.layout(owner,theme,'viewer',68)
            assert b.js('return [...document.querySelectorAll("[data-admin-only]")].every(e=>!e.getClientRects().length)')
            b.click('#routeBack button')
            b.until(f'document.querySelector("#dashboardApp").dataset.route==={json.dumps(owner)}')
            count+=1
    print('PASS viewer-only VPN/server child routes, return navigation and dock',theme,flush=True)
assert count==24 and not b.posts
b.flags.update(role='admin',health='good');b.goto();b.until(b.HEALTHY)
for theme in b.THEMES:
    b.set_theme(theme);b.nav('vpn');assert b.child('vpn','create')
    b.js('document.querySelector("#newName").value="labOnly";return true;')
    b.click('#createBtn');b.until('document.querySelector("#modal[open] #safeDecision")')
    assert b.js('return document.querySelector("#modalClose").textContent==="Quay lại"')
    b.click('#modalClose');b.until('!document.querySelector("#modal[open]")')
    b.click('#createBtn');b.until('document.querySelector("#modal[open] #safeDecision")')
    b.outside_dialog();b.until('!document.querySelector("#modal[open]")')
    assert b.js('return document.querySelector("#newName").value==="labOnly"')
    assert not b.posts
    print('PASS create client confirmation, backdrop and back preserve input and send no POST',theme,flush=True)
b.click('#createBtn');b.until('document.querySelector("#modal[open] #safeDecision")')
b.click('#safeDecision button[type=submit]')
b.until('document.querySelector("#dashboardApp").dataset.route==="devices"&&document.querySelector("#modal[open] .qr")')
assert [row[0] for row in b.posts]==['/api/client/create','/api/client/config'],b.posts
assert b.posts[0][1].get('name')=='labOnly' and all(row[2]=='synthetic' for row in b.posts)
b.click('#modalClose');b.until('!document.querySelector("#modal[open]")')
b.server.shutdown()
print('PASS confirmed create has explicit synthetic CSRF, QR result, clean close; 24 viewer child routes.',flush=True)
