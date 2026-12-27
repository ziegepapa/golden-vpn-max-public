#!/usr/bin/env bash
# Runs a real Linux WebKitGTK browser on an authenticated virtual X11 display.
# Requires Xorg's dummy video driver, XTest, xauth, WebKitGTK 4.1 and the local fixture dependencies.
# Synthetic responses only; never connects to a remote Dashboard or test VPS.
set -euo pipefail
fixture=${1:?Usage: run_webkit_qa.sh BASELINE_DIRECTORY EVIDENCE_OUTPUT_DIRECTORY}
out=${2:?Usage: run_webkit_qa.sh BASELINE_DIRECTORY EVIDENCE_OUTPUT_DIRECTORY}
root=$(cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
xp=
trap 'if [[ -n ${xp:-} ]]; then kill "$xp" 2>/dev/null || true; wait "$xp" 2>/dev/null || true; fi; rm -rf "$tmp"' EXIT
cat > "$tmp/Xorg.conf" <<'EOF'
Section "ServerFlags"
 Option "AutoAddDevices" "false"
 Option "AllowMouseOpenFail" "true"
EndSection
Section "Device"
 Identifier "dummy"
 Driver "dummy"
 VideoRam 16000
EndSection
Section "Monitor"
 Identifier "monitor"
 HorizSync 5.0-1000.0
 VertRefresh 5.0-200.0
 Modeline "1080x1100" 120.00 1080 1100 1160 1240 1100 1103 1109 1120
EndSection
Section "Screen"
 Identifier "screen"
 Monitor "monitor"
 Device "dummy"
 DefaultDepth 24
 SubSection "Display"
 Depth 24
 Modes "1080x1100"
 EndSubSection
EndSection
EOF
# Unix-domain bind is not available in all managed containers. This ephemeral
# display requires a random X11 authentication cookie and runs inside the local lab.
display_num=${GOLDEN_X_DISPLAY_NUMBER:-97}
export DISPLAY="127.0.0.1:$display_num" XAUTHORITY="$tmp/Xauthority" GDK_BACKEND=x11
export GSETTINGS_BACKEND=memory
export PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME=${GOLDEN_CACHE_DIR:-"$tmp/cache"}
mkdir -p "$XDG_CACHE_HOME"
touch "$XAUTHORITY"; chmod 0600 "$XAUTHORITY"
xauth -f "$XAUTHORITY" add "$DISPLAY" MIT-MAGIC-COOKIE-1 "$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
Xorg ":$display_num" -config "$tmp/Xorg.conf" -logfile "$tmp/Xorg.log" -noreset -nolisten local -nolisten unix -listen tcp -auth "$XAUTHORITY" >"$tmp/Xorg.stderr" 2>&1 &
xp=$!
python3 - <<'PY'
import ctypes as C,time
x=C.CDLL('libX11.so.6')
x.XOpenDisplay.argtypes=(C.c_char_p,)
x.XOpenDisplay.restype=C.c_void_p
x.XCloseDisplay.argtypes=(C.c_void_p,)
for _ in range(50):
    d=x.XOpenDisplay(None)
    if d:
        x.XCloseDisplay(d)
        break
    time.sleep(.10)
else: raise SystemExit('Authenticated X11 display unavailable')
PY
if [[ ${GOLDEN_EXTRA:-} =~ ^(supplement|states_live|risk_ui|nav_extended|device_counters|wg_access_ui)$ ]]; then
 python3 "$root/$GOLDEN_EXTRA.py" "$fixture" "$out"
elif [[ ${GOLDEN_COLD_TRIALS:-0} -gt 0 ]]; then
 for ((i=0;i<GOLDEN_COLD_TRIALS;i++)); do
    mkdir -p "$tmp/cold-$i"; XDG_CACHE_HOME="$tmp/cold-$i" GOLDEN_COLD=1 python3 "$root/browser_r4.py" "$fixture" "$out"
 done
else
 python3 "$root/browser_r4.py" "$fixture" "$out"
fi
