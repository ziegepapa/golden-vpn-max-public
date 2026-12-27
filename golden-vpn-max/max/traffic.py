"""Conservative WAN totals from kernel counters. Preserve original v1.3+ ledger/since."""
import re,time
from pathlib import Path
from safeio import get,put
def sample(path,wan,root=Path('/sys/class/net'),boot=Path('/proc/sys/kernel/random/boot_id'),now=time.time):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,15}',wan): raise ValueError
    t=int(now())
    vals=[int((root/wan/'statistics'/f).read_text()) for f in ('rx_bytes','tx_bytes')]
    if t<0 or any(v<0 for v in vals): raise ValueError
    bid=boot.read_text().strip(); month=time.strftime('%Y-%m',time.gmtime(t))
    try: d=get(path)
    except FileNotFoundError: d={'month':month,'months':0,'all':0,'boot':bid,'last':vals,'since':t,'gaps':0}
    # Keep the existing UTC month accounting; no reset at hotfix and no retroactive reallocation.
    if not isinstance(d,dict) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',d.get('month','')) or d['month']>month or not isinstance(d.get('boot'),str) or not isinstance(d.get('last'),list) or len(d['last'])!=2 or any(type(v)!=int or v<0 for v in [*d['last'],d.get('all'),d.get('months'),d.get('since'),d.get('gaps')]) or d['since']>t or d['months']>d['all']:
        raise ValueError('traffic ledger unavailable')
    # Across boot or counter reset only add observed current counters; previous unsampled bytes unknown.
    if bid!=d['boot'] or any(a<b for a,b in zip(vals,d['last'])): delta=sum(vals); d['gaps']+=1
    else: delta=sum(a-b for a,b in zip(vals,d['last']))
    if d['month']!=month: d['month']=month; d['months']=0; d['gaps']+=1
    d['all']+=delta; d['months']+=delta; d['last']=vals; d['boot']=bid; put(path,d)
    return {'status':'PASS','version':'1.4','month':f'{d["months"]/1073741824:.3f} GiB','all':f'{d["all"]/1073741824:.3f} GiB','month_key':d['month'],'month_basis':'UTC','since':d['since'],'sample_time':t,'gaps':d['gaps']}
