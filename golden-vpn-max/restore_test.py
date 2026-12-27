#!/usr/bin/env python3
"""Read-only encrypted backup rehearsal on a local lab. No system restore mode."""
import getpass,os,sys,tempfile,warnings
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'max'))
from encrypted_backup import verified_rehearsal
if __name__=='__main__':
    os.umask(0o077)
    try:
        if len(sys.argv)!=3: raise ValueError()
        warnings.filterwarnings('error',category=getpass.GetPassWarning)
        p=Path(sys.argv[1]).absolute()
        phrase=getpass.getpass('Passphrase backup (không hiển thị): ')
        with tempfile.TemporaryDirectory(prefix='golden-restore-test-') as scratch:
            result=verified_rehearsal(p,sys.argv[2],phrase,Path(scratch))
        print('PASS: AES-256-GCM + SHA256 + manifest + '+str(result['entries'])+' file; thư mục thử đã xóa. Không phục hồi hệ thống live.')
    except Exception: sys.exit('Chưa kiểm chứng được: kiểm tra passphrase, checksum, quyền file/thư mục và tài nguyên. Không ghi live.')
