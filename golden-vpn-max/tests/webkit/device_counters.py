"""Recheck the device rows against the actual per-peer byte counters."""
import browser_r4 as b
b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,440,956)
b.wait(.35)
b.goto()
b.until(b.HEALTHY)
for theme in b.THEMES:
    b.set_theme(theme)
    b.nav('overview')
    b.verify_content('overview','admin')
    b.nav('vpn')
    assert b.child('vpn','devices')
    assert b.js('return [...document.querySelectorAll(".device-row")].filter(e=>e.innerText.includes("3 KiB")).length===2;')
    b.layout('vpn',theme,'admin',68)
    b.screenshot('screen-devices-'+theme)
    b.click('[data-dmc-view=online]')
    b.until('document.querySelectorAll(".device-row").length===1 && document.querySelector(".device-row").innerText.includes("iPhone")')
    b.click('[data-dmc-view=all]')
    b.until('document.querySelectorAll(".device-row").length===2')
    print('PASS 2 devices x 3 KiB = 6 KiB Overview, LIVE then all,',theme,flush=True)
assert not b.posts
b.server.shutdown()
