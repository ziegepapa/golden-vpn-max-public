"""Heuristic source-only privacy scan, no original runtime state read."""
import re
from pathlib import Path
root=Path(__file__).parent
checks={
 'wireguard secret assignment':re.compile(r'(?im)^\s*(?:PrivateKey|PresharedKey)\s*=\s*[A-Za-z0-9+/]{43}=\s*$'),
 'PEM private key':re.compile(r'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----'),
 'Telegram bot token':re.compile(r'\b\d{5,20}:[A-Za-z0-9_-]{30,100}\b'),
 'private deployment marker':re.compile(r'(?i)\b(?:FINAL_BACKUPS_KEEP|(?:private|production)[-_](?:deployment[-_])?inventory\.(?:json|txt)|(?:private|production)[-_]hostname\.txt)\b'),
 'GitHub token':re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b'),
 'AWS access key ID':re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
 'email or private user identification':re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.(?:com|net|org|de)\b'),
 'OCI credentials':re.compile(r'ocid1\.(?:tenancy|user|instance)\.[a-z0-9.]+'),
}
count=0
for p in root.rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts or p.name in ('secret_scan.py','SHA256SUMS'):continue
    if p.name=='e5_state.json':raise SystemExit('FAIL: runtime E5 state included')
    if p.suffix=='.png' and p.parent==root/'tests/evidence/previews':
        # Only raw, metadata-free Cairo screenshots from the synthetic browser.
        raw=p.read_bytes()
        if raw[:8]!=bytes.fromhex('89504e470d0a1a0a'):raise SystemExit('FAIL: invalid PNG')
        offset=8
        chunks=[]
        while offset+12<=len(raw):
            size=int.from_bytes(raw[offset:offset+4],'big')
            chunks.append(raw[offset+4:offset+8])
            offset+=size+12
        if offset!=len(raw) or chunks[:1]!=[b'IHDR'] or chunks[-1:]!=[b'IEND'] or set(chunks)-{b'IHDR',b'IDAT',b'IEND',b'bKGD'}:
            raise SystemExit('FAIL: unexpected PNG data')
        continue
    try:s=p.read_text()
    except UnicodeError:raise SystemExit('FAIL: unexpected binary')
    for n,r in checks.items():
        if r.search(s):raise SystemExit('FAIL: '+n+' in '+str(p.relative_to(root)))
    count+=1
print(f'PASS: {count} text files, heuristic patterns; no real keys/tokens/personal branding detected. Not proof of absence of every secret.')
