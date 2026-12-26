# Healthchecks bên ngoài — độc lập với VPS
Bot và Agent chạy trên chính VPS, nên không thể gửi cảnh báo nếu toàn bộ VPS mất mạng/tắt. Dùng check **ngoài VPS** (Healthchecks.io) nhận ping đi ra mỗi 5 phút; đặt Period = 5 phút, Grace = 5 phút hoặc dài hơn nếu cần; bật thông báo Down/Up tại chính tài khoản Healthchecks của bạn. Mất tín hiệu chỉ chứng minh bên ngoài không nhận ping: VPS/mạng/DNS/tiến trình gửi ping có thể có lỗi, không tự kết luận WireGuard hỏng. Giữ cảnh báo phục hồi riêng. Link ping là thông tin bí mật; không gửi vào chat, không ghi vào ZIP, không đưa trên dòng lệnh curl.

**Máy đang chạy:** nếu đã có `golden-vps-heartbeat.timer` và check ngoài hoạt động, giữ nguyên. Nâng cấp/rollback AIO không cài, sửa hoặc dừng heartbeat hiện có. Không thêm cổng inbound, HTTPS công cộng, Mini App hoặc quyền Dashboard.

**Máy mới:** nếu muốn giám sát ngoài, tạo check trong tài khoản Healthchecks riêng và chọn UUID Ping URL. Sau khi hoàn tất cài AIO và nhập SSH trên đúng VPS mới, khối sau là thiết lập tùy chọn một lần, từ chối nếu có bất kỳ file heartbeat cũ. Không chạy nếu không dùng dịch vụ ngoài.
```bash
(
  set +x
  set -euo pipefail
  umask 077
  sudo -v
  for f in /etc/golden-vps-heartbeat.curl /etc/systemd/system/golden-vps-heartbeat.service /etc/systemd/system/golden-vps-heartbeat.timer; do
    if sudo test -e "$f" || sudo test -L "$f"; then
      echo 'STOP: heartbeat đã tồn tại; giữ nguyên.'; exit 1
    fi
  done
  read -rsp 'Dán Ping URL UUID (ẩn): ' url </dev/tty
  echo
  [[ $url =~ ^https://hc-ping\.com/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]] || { echo 'STOP: URL không hợp lệ'; exit 1; }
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
Sau đó kiểm tra trang check bên ngoài đã nhận ping. Chỉ khi nhận ping và bắt được cảnh báo Down/Up trong một bài diễn tập riêng trên môi trường được phép mới gọi là nghiệm thu live. Không cố ý ngắt mạng VPS chính. Không chia sẻ Ping URL, không dùng `cat`/debug URL bí mật.

Nếu chọn bỏ thiết lập này trên máy mới, tắt timer và service trước, chỉ xóa đúng ba file do khối trên tạo nếu bạn xác nhận chúng không phải thiết lập có từ trước; daemon-reload. Cũng tắt check trên tài khoản dịch vụ ngoài để không phát cảnh báo giả. Rollback mã Golden không thay đổi thiết lập này.

Tham chiếu: https://healthchecks.io/docs/configuring_checks/ . Kiểm chứng ở gói này: cú pháp và thiết kế kết nối ra ngoài; chưa sử dụng Ping URL thật, chưa kiểm tra Down/Up trên tài khoản người dùng.
