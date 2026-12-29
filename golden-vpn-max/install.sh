#!/bin/bash
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/sbin:/usr/local/bin
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUTF8=1
cd -- "$(dirname -- "$0")"
say() {
  case "${GOLDEN_LANGUAGE:-en}" in
    vi) printf '%s\n' "$1";;
    de) printf '%s\n' "$3";;
    *) printf '%s\n' "$2";;
  esac
}
if [[ -f REVIEW_HOLD ]]; then say 'Bản review chưa cho phép chạy.' 'This review bundle cannot be run.' 'Dieses Review-Paket kann nicht ausgeführt werden.'; exit 2; fi
if [[ ( ${1:-} != --trial && ${1:-} != --rollback-final ) || $# != 1 ]]; then
  say 'Chưa phát hành chính thức. Chỉ thử trên VPS sạch: sudo bash install.sh --trial' 'Public Preview only. Test on a clean VPS: sudo bash install.sh --trial' 'Nur Public Preview. Auf neuem VPS testen: sudo bash install.sh --trial'; exit 2
fi
if [[ $EUID != 0 || ! -t 0 ]]; then
  say 'Cần sudo, trong phiên SSH có TTY và bộ cài đã xác minh SHA-256.' 'Requires sudo, an SSH TTY and a SHA-256 verified bundle.' 'sudo, SSH-TTY und SHA-256-geprüftes Paket erforderlich.'; exit 2
fi
umask 077
# The launcher and the archive digest are the trust boundary. Run exactly
# the companion loader we shipped, before copying any untrusted entries.
exec /usr/bin/python3 -IB -c '
import hashlib, os
fd=os.open("stage_bundle.py", os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
data=os.read(fd, 65536)
if hashlib.sha256(data).hexdigest() != "81a96dd50eeacd8f4ac7128a416c3615e9bae48848574121df79fdeaf9e187e6":
    raise SystemExit("STOP: "+{"vi":"Mã chuẩn bị bộ cài không khớp.","de":"Paket-Loader stimmt nicht überein."}.get(os.environ.get("GOLDEN_LANGUAGE"),"Bundle loader hash mismatch."))
exec(compile(data,"stage_bundle.py","exec"))
' "$1"
