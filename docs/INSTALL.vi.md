> **Ứng viên Preview 3.1 R2 — chỉ thử nghiệm, chưa phát hành.** Dùng jsDelivr HTTPS dự phòng StevenBlack và chặn dữ liệu cũ hơn cache. Nội dung Preview 3 bên dưới là lịch sử. Xem [nghiệm thu R2](../R2_ACCEPTANCE.md). Không cài trên production.

> **PUBLIC PREVIEW 3:** Máy thử Ubuntu sạch, không nâng cấp máy đang chạy. Chưa phải Final hoặc bản production-ready.

> **Tình trạng nguồn tải (31/12/2026):** Feed HaGeZi Multi Normal bắt buộc trả về HTTP 404. Hoãn cài mới trong lúc feed chưa truy cập được; Preview 3 có thể STOP ở bước DNS/Gravity. Không thay feed hoặc ép vượt kiểm tra. Xem [ghi chú nguồn tải](../THIRD_PARTY_NOTICES.md#upstream-availability-note-31-december-2026).

Installer mặc định tiếng Anh. Chọn tiếng Việt bằng `sudo env GOLDEN_LANGUAGE=vi bash install.sh --trial` hoặc tiếng Đức bằng `sudo env GOLDEN_LANGUAGE=de bash install.sh --trial`. CLI: `sudo env GOLDEN_LANGUAGE=vi golden doctor`. Telegram: `sudo golden telegram language vi`. Dashboard đổi ở Settings.

Khi thấy bản rà soát firewall, đối chiếu từng rule nền và mở rộng với chính sách máy và nhà cung cấp. Chỉ khi nhận ra và chấp nhận toàn bộ, nhập cụm `APPROVE hostname digest` chính xác mà installer hiển thị. Nếu có rule lạ, Enter để dừng; không flush, không lấy phê duyệt máy khác, không ghi đè phê duyệt cũ. Giữ SSH TCP 22, VPN UDP 51820; không mở DNS 53 hay Dashboard 8888 ra Internet.

# Cài mới bằng Termius (VI)

Chỉ thử nghiệm cài mới trên máy **Ubuntu 24.04 LTS sạch**, không giới hạn nhà cung cấp. Không cần tài khoản Oracle, .gvb, thông tin hay profile của người phát triển. Cài sạch Oracle E2.1.Micro đã đạt theo xác nhận người vận hành; các nền tảng khác và nghiệm thu đầy đủ vẫn chưa xác minh.

Điều kiện máy:
- VM đầy đủ hoặc máy vật lý AMD64/ARM64, systemd PID 1, kernel và quyền mạng hỗ trợ WireGuard, iptables/ip6tables; không dùng container bị giới hạn.
- RAM tối thiểu 1 GB (preflight cần tổng RAM từ 900 MiB và khả dụng từ 350 MiB), khuyến nghị 2 GB; còn ít nhất 5 GiB đĩa trống.
- DNS và Internet đi ra hoạt động; endpoint IPv4 công khai truy cập được hoặc tên miền trỏ tới IPv4 đó. Nếu bộ cài nhận diện được IPv4 công khai của máy thì endpoint phải khớp. Mạng máy không trùng 10.66.66.0/24.
- Tài khoản thường có sudo, SSH có TTY, console cứu hộ và snapshot hoặc backup hệ điều hành có thể khôi phục.

Dùng VPS thử sạch, chưa cài Golden VPN, DNS hay VPN khác.

## 1. Chuẩn bị

Áp dụng nguyên tắc firewall **inbound (đi vào từ Internet)** giống nhau cho mọi nhà cung cấp, ưu tiên rule stateful.

| Dịch vụ | Giao thức / cổng đích | Rule inbound công khai |
|---|---|---|
| SSH quản trị | TCP 22 | Mở; giới hạn nguồn đến IP/CIDR quản trị tin cậy nếu có thể |
| WireGuard | UDP 51820 | Mở từ IPv4 client; dùng 0.0.0.0/0 nếu iPhone/máy khách thường xuyên đổi mạng |
| DNS riêng | TCP/UDP 53 | Không mở |
| Dashboard | TCP 8888 | Không mở |

- Không mở DNS 53 hay Dashboard 8888 ra Internet, kể cả IPv6 và NAT/port forwarding. Hai dịch vụ dùng qua WireGuard tại 10.66.66.1. Không cần mở HTTP/HTTPS công khai.
- Ưu tiên chặn kết nối inbound không được phép ở firewall cloud/mạng ngoài; giữ phản hồi kết nối established/related, ICMP/PMTU cần thiết và quyền quản trị. Không mở toàn bộ inbound. Giữ kết nối đi ra cho cập nhật hệ điều hành, tải HTTPS, phân giải DNS (Unbound cần TCP/UDP 53 outbound), đồng bộ thời gian, chuyển tiếp lưu lượng VPN và Telegram/Healthchecks tùy chọn.
- Giữ phiên SSH hiện tại và console cứu hộ trước khi chỉnh firewall ngoài. Thử phiên SSH thứ hai. Không bỏ rule thiết yếu của nhà cung cấp hoặc sao chép/phê duyệt mù snapshot firewall.

### Ví dụ vị trí thiết lập

| Môi trường | Nơi cấu hình cùng bộ rule |
|---|---|
| Oracle Cloud (OCI) | [Security Lists](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securitylists.htm) của subnet hoặc/và Network Security Group gắn với VNIC. Kiểm tra mọi rule allow có hiệu lực; giữ nguyên rule instance-service/metadata cần thiết của Oracle. |
| Hetzner Cloud | [Cloud Firewall](https://docs.hetzner.com/cloud/firewalls/overview/) gắn trực tiếp với server hoặc qua label. |
| DigitalOcean | [Cloud Firewall](https://docs.digitalocean.com/products/networking/firewalls/getting-started/quickstart/) gắn đúng Droplet. |
| Vultr | [Firewall Group](https://docs.vultr.com/products/network/firewall-groups/management/link) gắn đúng instance. |
| Máy chủ tự quản / VM riêng | Firewall router/mạng ngoài; nếu sau NAT, forward UDP 51820 vào máy này, chỉ forward TCP 22 khi cần SSH từ xa và giới hạn nguồn tin cậy. Không forward 53 hay 8888. Cần IPv4 công khai truy cập được; CGNAT không có chuyển tiếp inbound là không đủ. Máy nối Internet trực tiếp, không có firewall ngoài, cần chuẩn bị rule host inbound tương đương đã được rà soát trước khi phơi máy ra Internet. |

Đây là ví dụ cấu hình, không phải chứng nhận cài thật trên từng nền tảng. Giao diện quản trị và tính năng có thể khác; xem tài liệu nhà cung cấp.

Golden quản lý và kiểm tra rule iptables/ip6tables trên host; không đọc được firewall cloud, NSG, Firewall Group, router, NAT hoặc bộ lọc ngoài phạm vi bảng host đã kiểm tra. UFW đang bật, rule host không hỗ trợ, dịch vụ đã tồn tại hoặc snapshot lạ có thể dẫn tới STOP/CHECK. Dùng máy thử sạch phù hợp, rà soát policy host mà không tắt bảo vệ, không flush rule, không tắt UFW trên máy đang chạy và không tự duyệt rule ngoài Golden. Giữ rule link-local của nhà cung cấp. Nếu exact-check không đạt thì dừng, không ép vượt kiểm tra. Đọc [giới hạn bảo mật](SECURITY_MODEL.md) và [chuỗi tải Pi-hole](SUPPLY_CHAIN.md).

## 2. Cài đặt và nghiệm thu
1. SFTP hai file Preview 3 .zip và .zip.sha256 vào HOME. Làm đúng mục 2 của [hướng dẫn cài](INSTALL.md). Kiểm SHA ngoài với mã SHA-256 công bố trên release Preview 3 riêng, checksum nội bộ và manifest. STOP nếu bất kỳ bước nào lỗi.
2. Vào thư mục VERIFIED DIRECTORY đã in, chạy **sudo bash install.sh --trial**. Chọn 3 để kiểm tra, chưa cài; chỉ khi VPS thử sạch đạt thì chạy lại và chọn 1. Xác nhận đúng hostname, endpoint VPS của bạn. Không ép vượt guard hoặc flush firewall.
3. SFTP hai profile HOME+/Full Tunnel mới trong ~/Golden-VPN-iPhone/, nhập WireGuard. Không gửi .conf/QR cho người khác. Bật VPN rồi truy cập dashboard tại http://10.66.66.1:8888. HOME+ chia tuyến, Full Tunnel đưa IPv4 qua VPN và chặn IPv6 (không cung cấp Internet IPv6).
4. Nếu muốn Telegram/Healthchecks, tạo bằng tài khoản của chính mình. Định kỳ xuất .gvb, lưu bên ngoài VPS cùng SHA256; passphrase lưu riêng. Test file-only không phải DR toàn hệ thống.
5. Kiểm tra theo [bảng nghiệm thu](ACCEPTANCE.md). Không khuyến nghị cài production mới trước khi thử thật.

Bộ cài có checkpoint và tmux. Nếu lỗi, đọc thông báo giữ checkpoint; chỉ tiếp tục bằng gói đã xác minh với đúng máy, user cũ. Không chạy rollback lịch sử trên VPS đang hoạt động. Snapshot cloud hoặc backup hệ điều hành có thể phục hồi là đường quay lui ngoài hệ thống.
