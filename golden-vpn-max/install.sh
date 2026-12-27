#!/bin/bash
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/sbin:/usr/local/bin
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUTF8=1
cd -- "$(dirname -- "$0")"
if [[ -f REVIEW_HOLD ]]; then printf '%s\n' 'Bản review chưa cho phép chạy.'; exit 2; fi
if [[ ( ${1:-} != --trial && ${1:-} != --rollback-final ) || $# != 1 ]]; then
  printf '%s\n' 'Chưa phát hành chính thức. Chỉ thử trên VPS sạch: sudo bash install.sh --trial'; exit 2
fi
if [[ $EUID != 0 || ! -t 0 ]]; then
  printf '%s\n' 'Cần sudo, trong phiên SSH có TTY và bộ cài đã xác minh SHA-256.'; exit 2
fi
umask 077
# The launcher and the archive digest are the trust boundary. Run exactly
# the companion loader we shipped, before copying any untrusted entries.
exec /usr/bin/python3 -IB -c '
import hashlib, os
fd=os.open("stage_bundle.py", os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
data=os.read(fd, 65536)
if hashlib.sha256(data).hexdigest() != "ffa82c55b783eda846789ed4ffec1e39b1f12b63a4e3b89fe134f599a9e1d2ed":
    raise SystemExit("STOP: Mã chuẩn bị bộ cài không khớp.")
exec(compile(data,"stage_bundle.py","exec"))
' "$1"
