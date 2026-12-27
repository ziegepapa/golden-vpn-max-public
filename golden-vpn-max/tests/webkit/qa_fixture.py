"""Synthetic states for isolated app testing; no VPN network."""
import time
CSP="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'"
def state():
    now=int(time.time())
    peers=[dict(public_key='fixture-'+str(i),name=n,ip='10.66.66.'+str(i+7),mode=m,status=s,online=s=='LIVE',risk=0,risk_level='LOW',managed=True,traffic='3 KiB',last_seen='1m' if s=='LIVE' else '30m',reasons=[],rx=1024,tx=2048) for i,(n,m,s) in enumerate([('HOME+','split','LIVE'),('Full-Tunnel','full','RECENT')])]
    clients=[dict(name=p['name'],kind='client',public_key=p['public_key'],ip=p['ip'],expiry_label='Forever') for p in peers]
    return dict(ok=True,app='GOLDEN_VPN_MAX_1.4',observed_at=now,peers=peers,devices=clients,summary=dict(peers=2,devices=2,online=1,peer_only=0,highrisk=0,high_at=35,watch_at=25),telegram_enabled=False,recovery=[dict(file='fixture',name_guess='restored',mtime='2026-12-16 21:00')],audit=[dict(action='backup.create',time='2026-12-16 21:00',detail='fixture')],health=dict(ok=True,fresh=True),intelligence=dict(status='PASS',title='Bình thường',sample_time=now,details=[dict(title='WireGuard',status='PASS',evidence='Kiểm tra nội bộ đạt.'),dict(title='Backup nội bộ',status='PASS',evidence='Manifest đã xác minh')],dns=dict(status='UNKNOWN')))
