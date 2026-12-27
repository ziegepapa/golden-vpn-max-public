"""Reproduce the portable, reviewed code/unit pins. Run during release, not install."""
import hashlib, json
from pathlib import Path
import migration as raw_migration

def sha(content): return hashlib.sha256(content).hexdigest()

def fingerprints():
    m=raw_migration
    ops=Path('ops/etc/systemd/system')
    app=Path('max')
    backup_timer=(b'[Unit]\nDescription=Golden VPN daily local config backup\n[Timer]\nOnCalendar=daily\nPersistent=true\n[Install]\nWantedBy=timers.target\n')
    return {
        'app':{p.relative_to(app).as_posix():sha(p.read_bytes()) for p in sorted(app.rglob('*')) if p.is_file() and '__pycache__' not in p.parts},
        'units':{k:sha(v) for k,v in {m.DASH:m.DASH_NEW,m.BROKER:m.BROKER_NEW,m.BACK:m.BACK_NEW,
                  m.TIMER:backup_timer,'golden-clean-agent.service':m.AGENT_NEW,
                  'golden-clean-agent.timer':m.AGENT_TIMER}.items()},
        'ops_units':{p.name:sha(p.read_bytes()) for p in sorted(ops.iterdir())}
    }

if __name__=='__main__':
    print(json.dumps(fingerprints(),indent=2,sort_keys=True))
