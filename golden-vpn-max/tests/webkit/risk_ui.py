"""Loopback HTTP -> WebKit. Serve a fresh state from the real broker and model.
Only WireGuard and the host filesystem are fixtures. No production data.
"""
import sys,time
from pathlib import Path
import browser_r4 as b
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import test_max
t=test_max.Fixtures()
try:
    t.setUp()
    t.create('lab')
    db=test_max.get(t.model.db)
    db['clients']={}
    test_max.put(t.model.db,db)
    tok,_=t.login()
    def high():
        d=t.req('/api/state',t=tok)
        assert d['summary']['highrisk']==1 and d['peers'][0]['risk']==35
        return d
    assert high()['intelligence']['status']=='CHECK'
    b.fixture=high
    b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,430,932)
    b.wait(.25)
    b.goto()
    b.until('document.querySelector("[data-metric=high-risk]")?.textContent==="1"')
    for theme in b.THEMES:
        b.set_theme(theme)
        b.nav('overview')
        b.until('document.querySelector("[data-metric=high-risk]")?.textContent==="1"')
        assert 'Máy chủ ổn' not in b.js('return document.querySelector(".hero-chips").innerText;')
        b.screenshot('risk-overview-'+theme)
        b.nav('vpn')
        b.until('document.querySelector("#vpnFlatRisk")?.textContent==="1"')
        b.screenshot('risk-vpn-'+theme)
        assert b.child('vpn','security')
        b.until('document.querySelector("#mainView").innerText.includes("Có 1 thiết bị cần xem xét") && document.querySelector(".device-title").innerText.includes("Rủi ro cao")')
        b.screenshot('risk-security-'+theme)
        assert not b.js("return window.__qaErrors")
        print('PASS synthetic unmanaged WireGuard peer -> actual model/API -> Overview=1, VPN=1, Security HIGH',theme,flush=True)
    assert not b.posts
finally:
    b.server.shutdown()
    t.doCleanups()
