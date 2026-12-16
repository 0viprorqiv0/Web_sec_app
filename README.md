# Web Security: SSL/TLS

Đồ án nghiên cứu cách SSL/TLS bảo vệ kết nối HTTPS qua mô hình cổng sinh viên dùng Nginx và Apache trên WSL 2.

| Tài liệu | Nội dung |
|---|---|
| [Giới thiệu Web-Sec](implement/Gioi-Thieu-Web-Sec.md) | Chức năng, kiến trúc và tình huống đăng ký chỗ cuối |
| [Report](Docs/Report.md) | Kiến trúc, cơ chế hoạt động và ứng dụng của SSL/TLS |
| [Tech Stack](implement/Tech-Stack.md) | Công nghệ đề xuất cho từng thành phần |
| [Việc còn lại](implement/TODO.md) | Checklist kiểm tra và cập nhật Web-Sec |
| [System Design](implement/System-Design.md) | Kiến trúc cổng sinh viên, luồng dữ liệu và tiêu chí nghiệm thu |
| [Pentest](implement/System-Design.md#73-báo-cáo-pentest) | Phạm vi báo cáo riêng của môn Pentest: [hướng dẫn testssl.sh](implement/Pentest-Testssl.md) · [triển khai và bằng chứng](implement/infra/pentest/README.md) |

## Quy tắc commit và merge

- Tạo nhánh riêng cho mỗi thay đổi, ví dụ `docs/tls-handshake`.
- Commit ngắn gọn, mô tả thay đổi; dùng tiền tố như `docs:`, `fix:` hoặc `feat:`. Ví dụ: `docs: update TLS handshake`.
- Mở pull request vào `main`, mô tả nội dung thay đổi và kiểm tra tài liệu, liên kết, hình ảnh liên quan.
- Chỉ merge sau khi được review và các kiểm tra cần thiết đã đạt; ưu tiên squash merge khi nhánh có nhiều commit nhỏ.

## Chạy thử

Xem [hướng dẫn dựng cổng sinh viên và kết quả kiểm tra](implement/infra/README.md).

[Bộ 34 ca kiểm thử](implement/infra/tests/Test-Cases.md) · [Phiếu ghi kết quả](implement/infra/tests/Test-Run.csv)

[Chạy kiểm thử tự động và xuất báo cáo HTML](implement/infra/tests/README.md)
