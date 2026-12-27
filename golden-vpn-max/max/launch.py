#!/usr/bin/env python3
"""Python -I ignores PYTHONPATH; import only from root-owned reviewed release."""
import sys,os,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
if __name__=='__main__':
    if (Path(__file__).resolve().parent.parent/'REVIEW_HOLD').exists(): sys.exit('Bản review chưa cho phép chạy dịch vụ.')
    mode=sys.argv.pop(1)
    if mode=='web': runpy.run_module('web',run_name='__main__')
    elif mode=='broker': runpy.run_module('broker',run_name='__main__')
    elif mode=='backup':
        sys.argv.append('backup'); runpy.run_module('broker',run_name='__main__')
    else: raise SystemExit(2)
