# Web Security: SSL/TLS

Tài liệu tìm hiểu SSL/TLS, từ nền tảng mật mã và chứng chỉ số đến cách giao thức hoạt động, ứng dụng và các vấn đề bảo mật.

## Nội dung

- [Tổng quan SSL/TLS](Docs/SSL-TLS-Report.md)
- [Mật mã và chứng chỉ số trong TLS](Docs/Cryptography-and-Digital-Certificates-in-TLS/Cryptography-and-Digital-Certificates-in-TLS.md)
- [Cách SSL/TLS hoạt động](Docs/SSL-TLS-Operation/SSL-TLS-Operation.md)
- [Ứng dụng và bảo mật SSL/TLS](Docs/SSL-TLS-Applications-Security/SSL-TLS-Applications-Security.md)

## Quy tắc commit và merge

- Tạo nhánh riêng cho mỗi thay đổi, ví dụ `docs/tls-handshake`.
- Commit ngắn gọn, mô tả thay đổi; dùng tiền tố như `docs:`, `fix:` hoặc `feat:`. Ví dụ: `docs: update TLS handshake`.
- Mở pull request vào `main`, mô tả nội dung thay đổi và kiểm tra tài liệu, liên kết, hình ảnh liên quan.
- Chỉ merge sau khi được review và các kiểm tra cần thiết đã đạt; ưu tiên squash merge khi nhánh có nhiều commit nhỏ.
