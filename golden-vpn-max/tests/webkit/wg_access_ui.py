"""Loopback browser; exercises only synthetic UI actions, not live identity."""
import browser_r4 as b
b.f(b.gtk,'gtk_window_resize',None,[b.P,b.C.c_int,b.C.c_int])(b.win,430,932)
b.flags.update(role='admin',health='good',auth_method='wireguard')
b.goto();b.until(b.HEALTHY)
assert not b.js('return !!document.querySelector("#loginForm")')
for theme in b.THEMES:
    b.set_theme(theme)
    b.nav('profile')
    b.label_click('Phiên đăng nhập')
    b.until('document.querySelector("dialog[open] [data-admin-only]")')
    b.label_click('Thu hồi','dialog[open]')
    b.until('document.querySelector(".session-sensitive-dialog[open]")')
    assert b.js('return document.querySelectorAll(".session-sensitive-dialog[open] input").length')==0,theme
    b.click('.session-sensitive-dialog[open] .session-dialog-back')
    b.until('!document.querySelector(".session-sensitive-dialog[open]")')
    b.label_click('Quay lại','dialog[open]')
    b.until('!document.querySelector("dialog[open]")')
    b.nav('server')
    assert b.child('server','recovery')
    b.until('document.querySelector("#backupList details summary")')
    b.click('#backupList details summary')
    b.click('#backupList details [data-export]')
    b.until('document.querySelector(".session-sensitive-dialog[open]")')
    assert b.js('return document.querySelectorAll(".session-sensitive-dialog[open] input[type=password]").length')==2,theme
    assert b.js('return !document.querySelector(".session-sensitive-dialog[open] input[autocomplete=current-password]")'),theme
    b.screenshot('wg-backup-dialog-'+theme)
    b.click('.session-sensitive-dialog[open] .session-dialog-back')
    b.until('!document.querySelector(".session-sensitive-dialog[open]")')
    print('PASS WireGuard session revoke and backup dialogs without dashboard password',theme,flush=True)
assert not b.posts
b.nav('profile')
b.label_click('Đăng xuất')
b.until('document.body.textContent.includes("Đã đóng phiên Dashboard")')
assert not b.js('return !!document.querySelector("#dashboardApp")')
assert b.posts==[('/api/logout',{},'synthetic')],b.posts
assert b.js('return document.querySelector("a.session-primary").getAttribute("href")')=='/'
print('PASS logout revokes session without silently reopening Dashboard',flush=True)
b.server.shutdown()
