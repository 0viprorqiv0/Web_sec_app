# Web Security & Pentest: SSL/TLS Assessment

Repository phục vụ song song hai đầu mục đồ án:
- **Web Security:** Nghiên cứu giao thức SSL/TLS và thiết kế cổng sinh viên HTTPS dùng Nginx, Apache, HAProxy trên WSL 2.
- **Pentest:** *TLS/SSL Configuration Assessment of Web Servers with testssl.sh* — đánh giá cấu hình yếu (baseline) và cấu hình chuẩn hóa (hardened) trên Nginx và Apache.

## Tài liệu chính (Web Security & Kiến trúc hệ thống)

| Tài liệu | Nội dung |
|---|---|
| [Report](Docs/Report.md) | Kiến trúc, cơ chế hoạt động và ứng dụng của SSL/TLS (Ch. 1–5) |
| [Tech Stack](implement/Tech-Stack.md) | Công nghệ đề xuất cho cổng sinh viên và bộ công cụ đánh giá TLS |
| [System Design](implement/System-Design.md) | Kiến trúc cổng sinh viên, luồng dữ liệu và tiêu chí nghiệm thu |
| [Research Archive](Docs/research/README.md) | Kho lưu trữ bản nháp Giai đoạn 1 (`layout.md`, `notes.md`, 3 bài lý thuyết, SVG) |
| [Pentest](Docs/Pentest-Report.md) | Báo cáo đánh giá cấu hình TLS/SSL máy chủ web bằng `testssl.sh` (xem thêm [mục 7.3](implement/System-Design.md#73-báo-cáo-pentest)) |

## Tài liệu Pentest, Thực hành Lab & Quy trình Nhóm (Giai đoạn 3)

| Tài liệu | Nội dung |
|---|---|
| [Pentest Report](Docs/Pentest-Report.md) | Mẫu báo cáo chính môn Pentest (Scope, `testssl.sh` matrix, Findings, Remediation) |
| [Rules of Engagement](Docs/Pentest-Rules-of-Engagement.md) | Phạm vi mục tiêu hợp lệ, chuẩn đánh giá (OWASP WSTG, RFC 9325), quy tắc chấm điểm |
| [testssl.sh Runbook & Q&A](Docs/TestSSL-Runbook-and-Defense-QA.md) | Hướng dẫn WSL 2 + OpenSSL 3.x, câu lệnh quét, triage false positive, PoC & hỏi đáp bảo vệ |
| [Team Kickoff Plan](Docs/Team-Kickoff-Plan.md) | Kế hoạch triển khai Giai đoạn 3, phân công 4 thành viên, DoD và kịch bản demo bảo vệ |
| [Lab Implementation Guide](implement/README.md) | Hướng dẫn chạy Docker Compose (`nginx`/`apache` baseline & hardened), tạo CA và chạy script |
| [Contributing Guide](CONTRIBUTING.md) | Quy trình nhánh/PR, ranh giới sở hữu 4 người, cảnh báo WSL 2 và checklist kiểm tra |
| [Repository & Agent Rules](AGENTS.md) | Quy tắc kỹ thuật cho thành viên và trợ lý AI (cờ `testssl.sh`, LF, chống bịa số liệu) |

## Quy tắc commit và merge

Xem chi tiết tại [CONTRIBUTING.md](CONTRIBUTING.md). Tóm tắt nhanh:

- Tạo nhánh riêng cho mỗi thay đổi, ví dụ `docs/tls-handshake` hoặc `lab/nginx-tls`.
- Commit ngắn gọn, mô tả thay đổi; dùng tiền tố như `docs:`, `fix:`, `lab:`, `pentest:` hoặc `feat:`. Ví dụ: `docs: update TLS handshake`.
- Mở pull request vào `main`, mô tả nội dung thay đổi và kiểm tra tài liệu, liên kết, line ending (`LF`), hình ảnh liên quan.
- Chỉ merge sau khi được review và các kiểm tra cần thiết đã đạt; ưu tiên squash merge khi nhánh có nhiều commit nhỏ.
