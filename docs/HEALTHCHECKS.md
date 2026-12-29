# Optional external heartbeat — Healthchecks

Golden's Agent and Telegram bot run on the VPS and cannot report a complete VPS shutdown or network outage from that same machine. An external check at [Healthchecks.io](https://healthchecks.io/docs/configuring_checks/) receives a heartbeat every five minutes. Set Period to 5 minutes, Grace to 5 minutes (or longer if appropriate), and configure Down/Up notifications in your own Healthchecks account.

A missing heartbeat means the external service did not receive a ping. It does **not** independently prove a WireGuard, DNS or Dashboard failure; the machine, network, DNS or ping process may be unavailable. No public inbound port is required. The ping URL is a secret; do not share it publicly, include it in a ZIP or paste it into a curl command line.

## Setup on a fresh test VPS (optional)

After completing and verifying [Clean Install](INSTALL.md) on your own disposable new VPS, create a check in your own account and select its UUID Ping URL. If a heartbeat already exists, preserve it and do not run the setup below. The following one-time SSH block refuses to continue when any of its three target files already exists. It uses a hidden TTY prompt and a root-only curl configuration, with silent service output. Do not run it on an existing production VPS or if you do not want the external integration.

```bash
(
  set +x
  set -euo pipefail
  umask 077
  sudo -v
  for f in /etc/golden-vps-heartbeat.curl /etc/systemd/system/golden-vps-heartbeat.service /etc/systemd/system/golden-vps-heartbeat.timer; do
    if sudo test -e "$f" || sudo test -L "$f"; then
      echo 'STOP: heartbeat already exists; leave it unchanged.'; exit 1
    fi
  done
  read -rsp 'Paste UUID Ping URL (hidden): ' url </dev/tty
  echo
  [[ $url =~ ^https://hc-ping\.com/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]] || { echo 'STOP: invalid Ping URL'; exit 1; }
  printf 'url = "%s"\n' "$url" | sudo install -o root -g root -m 600 /dev/stdin /etc/golden-vps-heartbeat.curl
  unset url
  sudo tee /etc/systemd/system/golden-vps-heartbeat.service >/dev/null <<'UNIT'
[Unit]
Description=Golden VPS outbound heartbeat
[Service]
Type=oneshot
ExecStart=/usr/bin/curl -q --config /etc/golden-vps-heartbeat.curl --proto =https --fail --silent --output /dev/null --connect-timeout 5 --max-time 15
TimeoutStartSec=20
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
UMask=0077
StandardOutput=null
StandardError=null
UNIT
  sudo tee /etc/systemd/system/golden-vps-heartbeat.timer >/dev/null <<'UNIT'
[Unit]
Description=Golden VPS heartbeat every five minutes
[Timer]
OnCalendar=*-*-* *:00/5:00
AccuracySec=5s
[Install]
WantedBy=timers.target
UNIT
  sudo chmod 644 /etc/systemd/system/golden-vps-heartbeat.{service,timer}
  sudo systemctl daemon-reload
  sudo systemctl enable --now golden-vps-heartbeat.timer
  sudo systemctl start golden-vps-heartbeat.service
  sudo systemctl list-timers golden-vps-heartbeat.timer --no-pager
)
```

Check your Healthchecks page for the first successful ping. A real Down/Up acceptance test must be conducted separately on an authorized disposable test VPS, with exactly one expected notification for each state. Never intentionally interrupt the production VPN for this test. If setup is interrupted after creating files, the next run will STOP; inspect the installation and recover only the files you know this setup created, instead of bypassing the guard.

## Optional removal on the test VPS

If you want to remove this integration, stop and disable the heartbeat timer and stop the service first. Remove only the three files created by the block above, and only after confirming that they were not a pre-existing setup. Reload systemd and disable the corresponding external check to prevent false alerts. Do not print the curl configuration or secret URL. Golden does not manage or remove pre-existing external checks as part of this Public Preview.

**Validation status:** the published package's offline tests cover syntax and outbound integration design. A real Ping URL and live Down/Up notifications have not been verified. See [Acceptance](ACCEPTANCE.md).

## Tóm tắt tiếng Việt

Healthchecks là tùy chọn để nhận heartbeat từ ngoài VPS, thường mỗi 5 phút (Period 5 phút, Grace 5 phút hoặc dài hơn tùy nhu cầu). Mất heartbeat chỉ cho thấy dịch vụ ngoài không nhận ping, không tự kết luận WireGuard hay DNS hỏng. Chỉ thực hiện khối lệnh trên VPS thử sạch đã cài Golden; nếu đã có heartbeat thì giữ nguyên. URL bí mật nhập qua TTY ẩn và lưu file root-only. Không gửi URL, không cố ngắt VPS production, không chạy lại để ép vượt STOP. Chưa nghiệm thu Down/Up thật.
