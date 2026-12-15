# Web Security: SSL/TLS

Đồ án nghiên cứu cách SSL/TLS bảo vệ kết nối HTTPS qua mô hình cổng sinh viên dùng Nginx và Apache trên WSL 2.

| Tài liệu | Nội dung |
|---|---|
| [Report](Docs/Report.md) | Kiến trúc, cơ chế hoạt động và ứng dụng của SSL/TLS |
| [Tech Stack](implement/Tech-Stack.md) | Công nghệ đề xuất cho từng thành phần |
| [System Design](implement/System-Design.md) | Kiến trúc cổng sinh viên, luồng dữ liệu và tiêu chí nghiệm thu |
| [Pentest](implement/System-Design.md#73-báo-cáo-pentest) | Phạm vi báo cáo riêng của môn Pentest |

## Quy tắc commit và merge

- Tạo nhánh riêng cho mỗi thay đổi, ví dụ `docs/tls-handshake`.
- Commit ngắn gọn, mô tả thay đổi; dùng tiền tố như `docs:`, `fix:` hoặc `feat:`. Ví dụ: `docs: update TLS handshake`.
- Mở pull request vào `main`, mô tả nội dung thay đổi và kiểm tra tài liệu, liên kết, hình ảnh liên quan.
- Chỉ merge sau khi được review và các kiểm tra cần thiết đã đạt; ưu tiên squash merge khi nhánh có nhiều commit nhỏ.
