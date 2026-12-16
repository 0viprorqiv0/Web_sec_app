# Contributing Guidelines

Hướng dẫn phối hợp cho nhóm 4 thành viên khi triển khai Giai đoạn 3 (Lab + Pentest bằng `testssl.sh` + hoàn thiện báo cáo và slide bảo vệ).

## 1. Quy trình nhánh, commit và Pull Request

- Không push trực tiếp lên `main`. Tạo nhánh mới cho từng phần việc độc lập:
  - `docs/<topic>` — chỉnh sửa tài liệu, báo cáo, runbook (`docs: ...`)
  - `lab/<component>` — Dockerfile, Nginx/Apache config, Compose, scripts (`lab: ...` hoặc `feat: ...`)
  - `pentest/<target>` — cập nhật kết quả đo, PoC, bảng đánh giá (`pentest: ...`)
  - `fix/<issue>` — sửa lỗi link, config, script (`fix: ...`)
- Commit ngắn gọn, rõ phạm vi, viết bằng tiếng Anh hoặc tiếng Việt nhất quán theo file đang sửa. Ví dụ:
  - `lab: add nginx baseline and hardened tls configs`
  - `pentest: fill testssl findings for nginx and apache`
  - `docs: archive raw theory drafts under Docs/research`
- Ưu tiên **Squash and merge** khi nhánh có nhiều commit sửa nhỏ để lịch sử `main` gọn gàng.

## 2. Phân công ranh giới sở hữu (4 thành viên)

Để tránh xung đột khi sửa cùng tệp (đặc biệt trên `Docs/Report.md` và `Docs/Pentest-Report.md`), mỗi thành viên phụ trách một vùng rõ ràng:

| Vai trò | Phạm vi sở hữu chính | Đầu ra cần bàn giao |
|---|---|---|
| **Member 1 (Team Lead / Infra & Integration)** | `README.md`, `implement/compose.yaml`, `implement/app/`, `implement/certs/`, tích hợp `Docs/Report.md` & `Docs/Pentest-Report.md` | Lab Compose chạy ổn định, bộ chứng chỉ local CA, rà soát PR vào `main` |
| **Member 2 (Nginx Target & Automated Scanning)** | `implement/nginx/*`, `implement/scripts/run-testssl.sh`, kết quả quét Nginx baseline/hardened | Cấu hình Nginx yếu vs. chuẩn, JSON/HTML `-oA` hợp lệ, bảng đối chiếu Nginx |
| **Member 3 (Apache Target & Manual PoC Verification)** | `implement/apache/*`, `implement/scripts/verify-poc.sh`, PoC thủ công `openssl s_client` / `curl` / `tshark` | Cấu hình Apache yếu vs. chuẩn, bằng chứng PoC tái lập được từng lỗ hổng |
| **Member 4 (Pentest Report, Triage & Defense Slides)** | `Docs/Pentest-Report.md`, `Docs/Pentest-Rules-of-Engagement.md`, triage false positives, slide & kịch bản hỏi đáp | Báo cáo Pentest hoàn chỉnh, đối chiếu CVSS + remediation diff, slide bảo vệ |

> **Lưu ý:** Nếu cần sửa file thuộc vùng của thành viên khác, mở PR nhỏ và tag người phụ trách file đó review trước khi merge.

## 3. Cảnh báo môi trường Windows + WSL 2 (Bắt buộc đọc)

- **Không chạy Docker Compose hoặc script sinh khóa từ `/mnt/c/...` (đặc biệt thư mục có dấu cách như `pentest prj`).**
  Hệ thống tệp NTFS qua DrvFs gán quyền `0777`, làm hỏng `chmod 600` trên private key và gây lỗi cho socket/volume. Hãy clone hoặc copy repo sang vùng `ext4` của WSL 2 (ví dụ `~/projects/Web_sec_app`) trước khi chạy `gen-certs.sh`, `docker compose`, hoặc `run-testssl.sh`.
- **Giữ chuẩn xuống dòng LF (`\n`):** `.gitattributes` và `.editorconfig` đã khóa `eol=lf` cho `*.sh`, `*.conf`, `*.cnf`, `Dockerfile*`, `*.yml`, `*.yaml`, `*.py`. Nếu mở bằng VS Code trên Windows, kiểm tra góc dưới bên phải hiển thị `LF` (không phải `CRLF`) trước khi lưu.
- **Không commit bí mật và file sinh tự động:** Kiểm tra `git status` trước khi commit để đảm bảo không lọt `*.key`, `*.crt`, `*.pem`, `.env`, `implement/certs/out/`, hoặc `implement/pentest-results/raw/`.

## 4. Checklist trước khi mở PR

- [ ] Chỉ sửa đúng phạm vi file của nhiệm vụ; không sửa đè nội dung bài của thành viên khác ngoài phạm vi PR.
- [ ] Tất cả script/config/YAML giữ nguyên line ending `LF` và biến đường dẫn đều được đặt trong ngoặc kép (`"$VAR"`).
- [ ] Mọi liên kết Markdown nội bộ, anchor `#...` và đường dẫn ảnh `![]()` đã kiểm tra tồn tại.
- [ ] Lệnh `testssl.sh` chỉ dùng cờ hợp lệ (`--ip=...`, `--add-ca`, `-p`, `-S`, `-P`, `-E`, `-U`, `-h`, `-oA`); **tuyệt đối không dùng `--sni` hay `--servername`**.
- [ ] Không đưa số liệu tự bịa vào báo cáo; mọi số liệu trong báo cáo phải có file log/JSON hoặc ảnh chụp kết quả chạy thực tế đối chứng.

## 5. Definition of Done (DoD)

### DoD cho Tài liệu / Báo cáo
- Nội dung rõ vai trò môn **Pentest** (*TLS/SSL Configuration Assessment of Web Servers with testssl.sh*), không trộn lẫn với tài liệu nháp.
- Có bảng tổng hợp phát hiện theo mức độ (Critical/High/Medium/Low/Info), CVSS, bằng chứng PoC, và đối chiếu Before -> After.
- Đọc lại từ mục lục đến kết luận và phần References đều hiển thị đầy đủ, không còn placeholder `[Chờ đo thực tế]`, `[Chờ đo]` hay `[Chờ re-test]` trước khi nộp.

### DoD cho Lab & Bằng chứng Pentest
- `docker compose up -d --build` khởi động đủ 5 service (`portal`, `nginx-baseline`, `apache-baseline`, `nginx-hardened`, `apache-hardened`) ở trạng thái healthy trong WSL 2.
- Chạy thành công `implement/scripts/run-testssl.sh` cho cả 4 endpoint (`:8443`, `:8444`, `:9443`, `:9444`) sinh đủ bộ `-oA` (`.json`, `.html`, `.csv`, `.log`).
- Chạy thành công `implement/scripts/verify-poc.sh` xác nhận baseline lỗi thật (`TLSv1.0`/`CBC`/thiếu HSTS) và hardened pass (`TLSv1.2+1.3`, AEAD+PFS, HSTS, no `0-RTT`).
