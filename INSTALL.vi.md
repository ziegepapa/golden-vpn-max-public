# Cài mới bằng Termius (VI)

Chỉ dành cho VPS Ubuntu 24.04 **thử nghiệm mới, chưa cài Golden VPN, DNS hoặc VPN khác**. Có quyền sudo, SSH có TTY, console và snapshot dự phòng. Không cần .gvb, thông tin hay profile của người phát triển.

1. Firewall cloud: SSH theo chính sách truy cập của bạn, UDP 51820 cho WireGuard. Không mở DNS 53 hoặc 8888 ra Internet. Đọc [giới hạn bảo mật](SECURITY_MODEL.md) và [chuỗi tải Pi-hole](SUPPLY_CHAIN.md) trước.
2. SFTP hai file Public Edition .zip và .zip.sha256 vào HOME. Làm đúng mục 2 của [hướng dẫn cài](INSTALL.md). Kiểm SHA ngoài với mã phát hành từ kênh tin cậy, checksum nội bộ và manifest. STOP nếu bất kỳ bước nào lỗi.
3. Vào thư mục VERIFIED DIRECTORY đã in, chạy **sudo bash install.sh --trial**. Chọn 3 để kiểm tra, chưa cài; chỉ khi VPS thử sạch đạt thì chạy lại và chọn 1. Xác nhận đúng hostname, endpoint VPS của bạn. Không ép vượt guard hoặc flush firewall.
4. SFTP hai profile HOME+/Full Tunnel mới trong ~/Golden-VPN-iPhone/, nhập WireGuard. Không gửi .conf/QR cho người khác. Bật VPN rồi truy cập dashboard tại http://10.66.66.1:8888. HOME+ chia tuyến, Full Tunnel đưa IPv4 qua VPN và chặn IPv6 (không cung cấp Internet IPv6).
5. Nếu muốn Telegram/Healthchecks, tạo bằng tài khoản của chính mình. Định kỳ xuất .gvb, lưu bên ngoài VPS cùng SHA256; passphrase lưu riêng. Test file-only không phải DR toàn hệ thống.
6. Kiểm tra theo [bảng nghiệm thu](ACCEPTANCE.md). Không khuyến nghị cài production mới trước khi thử thật.

Bộ cài có checkpoint và tmux. Nếu lỗi, đọc thông báo giữ checkpoint; chỉ tiếp tục bằng gói đã xác minh với đúng máy, user cũ. Không chạy rollback lịch sử trên VPS đang hoạt động. Snapshot cloud là đường quay lui ngoài hệ thống.
