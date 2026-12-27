"""Fail on any slow trial, extra trial, incomplete verdict or repeated startup fetch."""
import re
import sys
from pathlib import Path
log=Path(sys.argv[1]).read_text()
def samples(label):
    return [float(v) for v in re.findall('^'+re.escape(label)+r'([0-9.]+)',log,re.M)]
first=samples('Cold fixture navigation to confirmed verdict: ')
ready=samples('Complete decision, two frames, 6 values, 5 buttons and effects enabled (wall seconds): ')
reads=samples('One state read: ')
print('First verdict',first,'Full',ready,'State calls',reads)
if len(first)!=3 or len(ready)!=3 or reads!=[1,1,1] or not all(0<a<=b<3 for a,b in zip(first,ready)):
    sys.exit('FAIL: need exactly three cold trials, all complete in less than three seconds')
print('PASS: all 3 complete trials below 3s')
