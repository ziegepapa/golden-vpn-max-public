"""Read-only verification of the R4 state contract on synthetic in-memory samples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
import test_max
import model
from unittest.mock import patch
key=test_max.fakekey(91)
dump=f"fixture\n{key}\t(none)\t(none)\t192.0.2.2/32\t999999\t1024\t2048\t0\n"
with patch.object(model,'run',return_value=dump.encode()):
    a=model.WG().stats()[key]
    assert (a['rx'],a['tx'],a['hs'])==(1024,2048,999999)
    print('PASS synthetic wg dump columns -> server RX 1024, TX 2048 -> peer receives 2048, sends 1024')
t=test_max.Fixtures()
try:
    t.setUp();t.create()
    k=t.model.state()['peers'][0]['public_key']
    for managed in (True,False):
        for muted in (False,True):
            for age,status in [(0,'LIVE'),(60,'LIVE'),(61,'RECENT'),(300,'RECENT'),(301,'RECENT'),(86400,'RECENT'),(86401,'STALE'),(None,'NEVER')]:
                db=test_max.get(t.model.db)
                if not managed:db['clients']={}
                db['meta'][k]={'mute':-1 if muted else 0,'trusted':'192.0.2.7:51820'}
                state={k:dict(endpoint='192.0.2.8:51820',hs=0 if age is None else 1000000-age,rx=1024,tx=2048)}
                with patch.object(model,'get',return_value=db),patch.object(t.wg,'stats',return_value=state),patch.object(model.time,'time',return_value=1000000):
                    t.model._activity={}
                    d=t.model.state();p=d['peers'][0]
                    assert p['activity_state']==('ACTIVE' if status=='LIVE' else 'UNKNOWN')
                    assert p['status']==status and p['last_seen']==('Never' if age is None else f'{age//60}m')
                    assert p['endpoint_changed'] and p['rx']==1024 and p['tx']==2048
                    assert d['summary']['online']==int(status=='LIVE') and d['summary']['highrisk']==int(not managed and not muted)
                    assert p['risk']==(0 if managed else 15 if muted else 35)
    print('PASS 32 state combinations: 60s ACTIVE, 61s+ not ACTIVE, initial old/absent handshake UNKNOWN, 86401s STALE. Endpoint change included.')
    print('PASS 0 managed, 15 muted unmanaged, 35 unmuted unmanaged. High count tested at 0 and 1.')
finally:t.doCleanups()
