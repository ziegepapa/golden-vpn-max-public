# Pi-hole và cài sạch

Đã đối chiếu cùng nội dung basic-install.sh qua tag v6.7 và commit f961c0b318cbfdb2e3e628e2f60c35952a915968 của pi-hole/pi-hole. SHA-256 tham chiếu là 755d4fe51cdfa29352df9e172f950acbe4da1d0a497ed9f3ba6e72c4c4bc29ba. Nguồn https://github.com/pi-hole/pi-hole/blob/f961c0b318cbfdb2e3e628e2f60c35952a915968/automated%20install/basic-install.sh

Đây là mẫu rà soát. Dòng 480–525 chọn tag từ Git khi clone/pull, dòng 2004–2040 lấy Core và Web, dòng 2068–2085 tải FTL từ releases/latest với SHA-1 cùng nguồn và dữ liệu macvendor. Gói apt và dữ liệu Gravity cũng thay đổi. Chưa xác minh độc lập toàn chuỗi. Cài sạch vẫn dùng https://install.pi-hole.net qua HTTPS kể cả khi chuyển hướng. Hệ thống tin vào dịch vụ phát hành tại thời điểm chạy với quyền root. Mã tải có thể khác mẫu rà soát.

Xem /var/lib/golden-clean/pihole-receipt.json (0600) trên máy thử. SHA-256 trước thực thi, rồi commit/tree Git và tag Core/Web, hash script trong Core, SHA-256 CLI và FTL cùng tag FTL sau cài. UNKNOWN hoặc completed=false là bằng chứng thiếu. Dữ liệu sau khi chạy chỉ hỗ trợ đối chiếu. Không có bảo đảm chống thay thế từ upstream. Không chạy cài sạch trong nâng cấp.

Khi nâng pin, lấy tag chính thức, đối chiếu commit và SHA-256 từ kênh độc lập, so diff và mọi đường tải. Cố định cả hai checkout và digest binary cho từng kiến trúc trước thực thi. Đối chiếu chữ ký nếu có. Dựng máy Ubuntu 24.04 trống, chụp snapshot, chạy INSTALL.md, thử gián đoạn và resume, kiểm tra receipt, DNS, Gravity, Doctor, firewall, VPN và reboot. Thử sai digest để chứng minh dừng trước thực thi. Chỉ chuyển từ HTTPS sang pin bắt buộc khi tất cả qua kiểm thử. Phát hành lại manifest và SHA ngoài.

V1.5.1: giới hạn tải script trực tiếp 2 MiB, vẫn HTTPS và receipt; không đổi nguồn upstream hoặc đặt pin giả. Chưa nghiệm thu mạng thật.
