# Golden backup container (.gvb) version 1

Không phải GPG; đây là envelope có version dùng AES-256-GCM (thư viện cryptography), không tự triển khai thuật toán AES. Input là tar.gz cấu hình giới hạn 32 MiB, chứa golden-manifest.json (map tên member sang SHA256), không bao gồm hệ điều hành hoặc binary package. Lưu kèm SHA256 của toàn ciphertext.

Định dạng byte:

| Offset | Dài | Dữ liệu |
|---|---:|---|
| 0 | 14 | ASCII GOLDEN-BACKUP + byte 0x01 |
| 14 | 16 | Salt ngẫu nhiên |
| 30 | 12 | Nonce ngẫu nhiên |
| 42 | N | AES-256-GCM ciphertext |
| 42+N | 16 | GCM authentication tag |

Key 32 byte = scrypt(UTF-8 passphrase, salt, N=32768, r=8, p=1). Toàn header 42 byte là AAD. Salt/nonce mới mỗi lần, không lưu key/passphrase. Giới hạn 16–128 ký tự, không newline/NUL; mật khẩu dashboard không được dùng làm passphrase. Cần passphrase khó đoán; không có key recovery. AES-GCM chỉ được coi là đúng khi finalize xác minh tag thành công, sau đó mới parse/extract dữ liệu. Kiểm SHA256 ciphertext riêng, đối chiếu manifest và từng file phục hồi; checksum một mình không xác thực tính nguyên gốc nếu cả file lẫn checksum bị thay. Kiểm tra file bất thường, kích thước, symlink, hardlink, traversal, member trùng; chỉ staging thư mục 0700, file 0600; xóa staging khi lỗi/thành công. Xóa file thường không bảo đảm secure erase trên SSD, và dữ liệu trong RAM có thể bị swap.

Công cụ restore_test.py nằm trong gói, không có mode apply. Nó đọc đường dẫn/ciphertext SHA256 từ đối số, hỏi passphrase bằng getpass, trả kết quả file-only bằng tiếng Việt. Cần Python + cryptography. Nên giữ ZIP nguồn để có thể kiểm chứng khi máy nguồn hỏng. Giải mã file không đồng nghĩa khôi phục đủ hệ thống hay tái sử dụng credential. Định dạng mới chưa được kiểm toán mật mã độc lập; cần nghiệm thu trên máy thử sạch trước khi sử dụng dữ liệu thật.

Tài liệu tham khảo: https://cryptography.io/en/stable/hazmat/primitives/symmetric-encryption/ ; https://docs.python.org/3/library/hashlib.html#hashlib.scrypt
