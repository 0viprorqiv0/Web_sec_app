# Kế hoạch Khởi động Giai đoạn 3 — Lab `testssl.sh`, Báo cáo & Bảo vệ

Tài liệu hướng dẫn nhóm 4 thành viên triển khai nhanh Giai đoạn 3 cho đề tài Pentest **"TLS/SSL Configuration Assessment of Web Servers with testssl.sh"**, đồng thời giữ sạch cấu trúc tài liệu Web Security hiện có.

---

## 1. Bối cảnh và nguyên tắc bắt buộc trước khi chạy Lab

1. **Tách rõ phạm vi 2 môn học:**
   - **Pentest (`testssl.sh`):** Trọng tâm là đánh giá cấu hình TLS/SSL của **Nginx** và **Apache** qua 4 endpoint tách biệt (`nginx-baseline:8443`, `apache-baseline:8444`, `nginx-hardened:9443`, `apache-hardened:9444`), cộng thêm cổng HTTP đối chứng (`:8080`).
   - **Web Security (`Report.md`, `System-Design.md`):** Trình bày lý thuyết TLS và thiết kế cổng sinh viên HAProxy/Flask/PostgreSQL. **Lưu ý:** Không quét `testssl.sh` qua HAProxy `:443` round-robin vì nhiều kết nối liên tiếp sẽ rẽ sang cả Nginx lẫn Apache, làm sai lệch kết quả.
2. **Làm việc trong WSL 2 `ext4`:**
   - Không chạy `gen-certs.sh`, `docker compose`, hoặc `run-testssl.sh` trực tiếp từ đường dẫn Windows có dấu cách (`/mnt/c/.../pentest prj/...`) do NTFS DrvFs gán quyền `0777` (hỏng `chmod 600` private key) và không hỗ trợ Unix socket.
   - Hãy clone/copy repo vào `~/projects/Web_sec_app` trong Ubuntu WSL 2 trước khi chạy thực nghiệm.
3. **Không tự bịa số liệu:** Mọi bảng điểm, log và bằng chứng trong [Pentest-Report.md](Pentest-Report.md) phải xuất phát từ đầu ra `-oA` và lệnh kiểm tra thủ công thực tế trên lab.

---

## 2. Phân công 4 thành viên (Role Split)

| Thành viên | Phụ trách kỹ thuật | Tệp sở hữu chính | Đầu ra bàn giao |
|---|---|---|---|
| **Member 1 — Team Lead / Infra & Integration** | Dựng lab Compose, Flask app tối giản, Local Root CA & chứng chỉ SAN `localhost` + `127.0.0.1`; rà soát PR | `README.md`, `implement/compose.yaml`, `implement/app/*`, `implement/certs/gen-certs.sh`, tích hợp `Report.md` | 5 container chạy healthy; `ca.crt`/`fullchain.pem` hợp lệ; cấu trúc `Docs/` gọn sạch |
| **Member 2 — Nginx Target & `testssl.sh` Automation** | Cấu hình `nginx-baseline` (yếu có chủ đích qua `@SECLEVEL=0`) và `nginx-hardened`; vận hành script quét | `implement/nginx/*`, `implement/scripts/run-testssl.sh` | Bộ `-oA` (`.json`, `.html`, `.csv`, `.log`) cho `:8443` và `:9443` |
| **Member 3 — Apache Target & Manual PoC Verification** | Cấu hình `apache-baseline` (`@SECLEVEL=0`) và `apache-hardened`; xác minh thủ công chứng minh lỗi thật | `implement/apache/*`, `implement/scripts/verify-poc.sh` | Bộ `-oA` cho `:8444` và `:9444`; log `openssl s_client`, `curl -I`, `tshark` (nếu dùng) |
| **Member 4 — Pentest Report, Triage & Slides** | Viết báo cáo Pentest, CVSS v3.1, phân loại false positives, đối chiếu Before/After và làm slide + kịch bản Q&A | `Docs/Pentest-Report.md`, `Docs/Pentest-Rules-of-Engagement.md`, slide thuyết trình | Báo cáo Pentest hoàn chỉnh không còn `[Chờ đo thực tế]` / `[Chờ đo]` / `[Chờ re-test]`, slide 10–12 trang, bộ Q&A |

Chi tiết quy tắc nhánh, PR và cảnh báo kỹ thuật xem tại [CONTRIBUTING.md](../CONTRIBUTING.md) và [AGENTS.md](../AGENTS.md).

---

## 3. Lộ trình triển khai Giai đoạn 3 (Milestones)

| Mốc | Công việc chính | Lệnh / Tài liệu tham chiếu | Tiêu chí hoàn thành (Gate) |
|---|---|---|---|
| **M1 — Setup Lab & Xác nhận cấu trúc `Docs/`** | **[Đã hoàn tất]** Clone/chạy Docker trên cả hai mô hình; sinh CA/cert; xác nhận cấu trúc `Docs/` và [Docs/research/](research/README.md) | `implement/README.md`, `implement/certs/gen-certs.sh` | `5/5` service lab + cụm `campus` chạy thực tế thành công |
| **M2 — Quét Baseline & Manual PoCs** | **[Đã hoàn tất]** Chạy `testssl.sh --full` trên `:8443` và `:8444` (`implement/pentest-results/raw/`); chạy `verify-poc.sh` | `implement/scripts/run-testssl.sh`, [TestSSL-Runbook-and-Defense-QA.md](TestSSL-Runbook-and-Defense-QA.md) | Có đủ `.json/.html/.log` cho `nginx-baseline` & `apache-baseline` |
| **M3 — Quét Hardened & Đối chiếu Portal** | **[Đã hoàn tất]** Quét `:9443` & `:9444` và chạy `run.py --phase all --mtls --strict` (`20261218T181145Z`) | `implement/nginx/hardened.conf`, `implement/apache/hardened.conf`, `implement/infra/pentest/run.py` | `0` lỗi Critical/Medium/Low trên Hardened; `8/8 AC-01..AC-08` đạt |
| **M4 — Báo cáo, Slide & Diễn tập** | Đã điền đủ số liệu thật vào `Pentest-Report.md` & `Pentest-Testssl.md`; hoàn thiện điền tên thành viên, làm slide 10–12 trang & diễn tập demo 5 phút | [Pentest-Report.md](Pentest-Report.md), [Pentest-Rules-of-Engagement.md](Pentest-Rules-of-Engagement.md) | 0 chỗ `[Chờ đo thực tế]`, đủ tên/MSSV nhóm, mọi link hợp lệ, chạy thử demo dưới 5 phút |

### Pre-flight & Troubleshooting Gate (Bắt buộc kiểm tra trước M2 / M3)

Thực hiện toàn bộ lệnh từ thư mục gốc trên vùng `ext4` WSL 2 (`cd ~/projects/Web_sec_app`):

1. **Xác nhận chứng chỉ PKI 2 tầng đã tạo:** `ls -l implement/certs/out/ca.crt implement/certs/out/fullchain.pem` (nếu thiếu: `chmod +x implement/certs/gen-certs.sh implement/scripts/*.sh && ./implement/certs/gen-certs.sh`).
2. **Xác nhận 5 container đang chạy khỏe:** `docker compose -f implement/compose.yaml ps` — tất cả `portal`, `nginx-baseline`, `apache-baseline`, `nginx-hardened`, `apache-hardened` đều phải ở trạng thái `Up` (`healthy`).
3. **Xác nhận công cụ sẵn sàng:** `testssl.sh --version` (hoặc `~/testssl.sh/testssl.sh --version`), `openssl version`, `jq --version`, `curl --version`.
4. **Xử lý nhanh sự cố WSL 2 thường gặp:**
   - *Lỗi `localhost` trỏ IPv6 `::1` gây `Connection refused` / treo probe:* Truyền thêm `--ip 127.0.0.1` cho wrapper (`./implement/scripts/run-testssl.sh --fast --ip 127.0.0.1`), hoặc `--ip=127.0.0.1` khi gọi `testssl.sh` trực tiếp.
   - *Lỗi `Permission denied` trên `.sh` hoặc `\r` (`CRLF`):* Chạy `chmod +x implement/certs/gen-certs.sh implement/scripts/run-testssl.sh implement/scripts/verify-poc.sh`; đảm bảo đã copy/clone sang `~/projects/Web_sec_app` (không chạy từ `/mnt/c/...`).
   - *Lỗi `testssl.sh` không tìm thấy file `ca.crt` hoặc PoC `openssl` tự ngắt TLS 1.0:* Luôn đứng ở `~/projects/Web_sec_app` và dùng `OPENSSL_CONF=implement/nginx/openssl-legacy.cnf` khi test PoC TLS 1.0/1.1.

---

## 4. Cấu trúc `Docs/` và kho lưu trữ `Docs/research/`

Các bản nháp lý thuyết và hướng dẫn biên tập Giai đoạn 1–2 đã được chuyển vào `Docs/research/` (xem [Docs/research/README.md](research/README.md)) để giảng viên/người chấm nhận diện ngay đâu là báo cáo chính tại `Docs/`:

| Nhóm tệp | Vị trí hiện tại | Vai trò |
|---|---|---|
| `Pentest-Report.md`, `Pentest-Rules-of-Engagement.md`, `TestSSL-Runbook-and-Defense-QA.md`, `Team-Kickoff-Plan.md` | Trực tiếp trong `Docs/` | **Bộ tài liệu chính môn Pentest** — cập nhật số liệu thực nghiệm đầy đủ vào đây. |
| `Report.md` | Trực tiếp trong `Docs/` | **Báo cáo chính môn Web Security** — giữ sạch Ch. 1–5; bổ sung Phần II (Ch. 6–9) khi hoàn thiện bài Web Security. |
| `SSL-TLS-Report.md`, `layout.md`, `notes.md` | Đã chuyển vào `Docs/research/` | Tài liệu tổng hợp cũ, đề cương 30 trang và quy ước viết nháp nội bộ. |
| `SSL-TLS-Operation/`, `Cryptography-and-Digital-Certificates-in-TLS/`, `SSL-TLS-Applications-Security/` | Đã chuyển vào `Docs/research/` | 3 bài nghiên cứu nền tảng của thành viên dùng để tham khảo nội bộ; đã tách khỏi các tệp nộp chính ở `Docs/`. |
| `images/*.svg` và `reverse-proxy.mmd` | Đã chuyển vào `Docs/research/images/` | Bộ sơ đồ SVG tách rời (trong khi `Report.md` đang nhúng trực tiếp sơ đồ Mermaid và 2 PNG đã cập nhật đường dẫn sang `research/...`). |

---

## 5. Kịch bản Demo Trực tiếp khi Bảo vệ (Live Defense Plan — 5 phút)

> **Nguyên tắc vàng:** Một lần chạy `testssl.sh` đầy đủ (đặc biệt cờ `-e` quét toàn bộ cipher) có thể mất nhiều phút cho mỗi endpoint. **Tuyệt đối không** chạy full scan cho cả 4 máy chủ trực tiếp trên bục bảo vệ.

### Chuẩn bị trước buổi chấm
1. Chạy trước `run-testssl.sh --full` trên WSL 2 để tạo sẵn bộ HTML/JSON/log cho cả 4 endpoint (`nginx-baseline`, `apache-baseline`, `nginx-hardened`, `apache-hardened`).
2. Mở sẵn 2 cặp báo cáo `.html` trên trình duyệt (Baseline vs. Hardened) để so sánh trực quan ngay khi giảng viên hỏi.
3. Chuẩn bị sẵn bản lưu dự phòng (log + HTML) ngoài vùng bị `.gitignore` trên máy trình chiếu phòng trường hợp Docker hoặc mạng gặp sự cố.

### Trình tự demo trực tiếp (~4–5 phút — chạy tất cả từ `cd ~/projects/Web_sec_app`)
1. **Bước 1 (30s) — Xác nhận lab đang chạy:** Chạy `docker compose -f implement/compose.yaml ps` cho thấy đủ 5 container (`portal`, `nginx-baseline`, `apache-baseline`, `nginx-hardened`, `apache-hardened`) đều `Up` (`healthy`).
2. **Bước 2 (60–90s) — Quét nhanh có mục tiêu (Targeted Fast Scan):** Chạy `./implement/scripts/run-testssl.sh --fast --target nginx-baseline` (hoặc thêm `--ip 127.0.0.1` nếu WSL 2 vướng IPv6; cờ `-p -P -U -h --add-ca`, không dùng `-e`) để chứng minh `testssl.sh` phát hiện trực tiếp TLS 1.0/1.1, cipher yếu và thiếu HSTS.
3. **Bước 3 (60s) — Manual PoC chứng minh khả năng khai thác & khắc phục:** Chạy `./implement/scripts/verify-poc.sh` (hoặc chạy tay 3 lệnh trọng tâm từ `~/projects/Web_sec_app`):
   - `OPENSSL_CONF=implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:8443 -servername localhost -tls1 -cipher 'DEFAULT:@SECLEVEL=0' </dev/null` -> handshake TLS 1.0 thành công (Baseline lỗ).
   - `OPENSSL_CONF=implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:9443 -servername localhost -tls1 -cipher 'DEFAULT:@SECLEVEL=0' </dev/null` -> bị từ chối (Hardened đạt).
   - `curl -I --cacert implement/certs/out/ca.crt https://localhost:9443` -> xác thực thành công qua Root CA lab (không dùng `-k`) và hiện header `Strict-Transport-Security`.
4. **Bước 4 (60s) — Trình bày báo cáo HTML đã lưu sẵn:** Mở file `.html` full scan của Nginx & Apache trong `implement/pentest-results/raw/` để chỉ chi tiết cipher suite, đánh giá lỗ hổng (`BREACH` triage, `SWEET32`, `ROBOT`, v.v.) và đối chiếu khắc phục.

---

## 6. Dàn ý Slide Thuyết trình Bảo vệ (10–12 slides)

Member 4 dựng bộ slide dựa trực tiếp trên [Pentest-Report.md](Pentest-Report.md) §1–6, kịch bản demo 5 phút ở Mục 5 và bộ Q&A ở [TestSSL-Runbook-and-Defense-QA.md](TestSSL-Runbook-and-Defense-QA.md):

| Slide | Chủ đề | Nội dung trọng tâm & Điểm nhấn ăn điểm |
|---|---|---|
| 1 | Trang bìa & Thành viên | Tên đề tài *TLS/SSL Configuration Assessment of Web Servers with testssl.sh*, tên/MSSV 4 thành viên, giảng viên |
| 2 | Mục tiêu, Phạm vi & RoE | Đối tượng (`Nginx` vs `Apache`), chuẩn đối chiếu (`OWASP WSTG-CRYP-01..04`, `RFC 9325/9846/10015`, `CVSS v3.1`), loại trừ quét trực tiếp HAProxy `:443` |
| 3 | Kiến trúc 2 lớp Lab thực nghiệm | Tách biệt **Isolated Lab** (`implement/compose.yaml`: `:8443/:8444` Baseline vs `:9443/:9444` Hardened) và **Web-Sec Portal** (`implement/infra/compose.yaml`: L1 `--ip` từng container + L2 HAProxy + L3 + DB mTLS) |
| 4 | Phương pháp & Bẫy kỹ thuật (`testssl.sh` + OpenSSL 3.5) | Quy trình 5 bước, bộ cờ hợp lệ (`--ip`, `--add-ca`, `-p -S -P -E -U -h -oA`), vì sao không dùng `--sni`/`--servername`, và lý do Baseline cần `@SECLEVEL=0` |
| 5 | Tóm tắt Kết quả Tổng thể (Before -> After) | Bảng đối chiếu `1C/1H/2M/39L–55L` (Baseline) giảm xuống `0C/0M/0L` (Hardened, chỉ còn `cert_revocation` lab CA) + `8/8 AC` đạt trên Portal |
| 6 | Phát hiện `TLS-01` & `TLS-02` (Giao thức & Cipher) | `TLS 1.0/1.1` + static RSA/CBC (`AES128-SHA`, `DHE-2048` trên Apache) dù đã bật TLS 1.3; PoC `openssl s_client` & khóa về AEAD+ECDHE + `ssl_early_data off` |
| 7 | Phát hiện `TLS-03`, `TLS-04`, `TLS-05` & Triage | HSTS + cookie `Secure/HttpOnly`, PKI 2 tầng (`server.crt` đứt chuỗi vs `fullchain.pem`), `Server: gunicorn` trên Apache vs `nginx`, sàng lọc `BREACH` (`/?course=SEC301`) |
| 8 | Kết quả Tự động hóa trên Web-Sec Portal (`run.py`) | Quét L1 `--ip` trên `campus_web`, đồng nhất SHA-256 qua HAProxy L2, `X25519MLKEM768` (OpenSSL 3.5), `0-RTT` rejected, `PT-14` PostgreSQL mTLS |
| 9 | Demo Trực tiếp (5 phút) | Chạy thực tế theo 4 bước Mục 5 (`docker compose ps`, `run-testssl.sh --fast`, `verify-poc.sh`, đối chiếu HTML đã lưu sẵn) |
| 10 | Điểm nhấn Phản biện (Q&A Highlights) | Tóm tắt nhanh 6 câu dễ bị hỏi: bẫy HAProxy `:443`, `@SECLEVEL=0`, `BREACH` triage, `Server: gunicorn` vs `nginx`, `X25519MLKEM768`, `mTLS` PostgreSQL |
| 11 | Lộ trình Khắc phục & Kết luận | Khuyến nghị ngắn/trung/dài hạn (tắt legacy TLS/RSA tĩnh, bật HSTS/tắt gzip nhạy cảm, ACME + OCSP stapling khi production), giới hạn `testssl.sh` (không quét HTTP/3 QUIC) |

---

## 7. Definition of Done (DoD) trước khi nộp bài

- [x] **Lab sạch & tái lập được:** Đã dựng và quét live thành công trên cả lab đối chiếu `implement/compose.yaml` lẫn cụm `campus` (`implement/infra/compose.yaml`); khi chuyển sang máy trình chiếu WSL 2 `ext4` vẫn chạy lại được bằng `gen-certs.sh` + `docker compose up -d --build`.
- [x] **Dữ liệu thật 100%:** Toàn bộ bảng kỹ thuật trong [Pentest-Report.md](Pentest-Report.md) và [Pentest-Testssl.md](../implement/Pentest-Testssl.md) đã cập nhật từ output thực tế tại `implement/pentest-results/raw/` và `implement/pentest/evidence/20261218T181145Z/`; chỉ còn điền `[Điền họ tên và MSSV các thành viên]`.
- [x] **Bảo mật Git:** `git status` không chứa `*.key`, `*.pem`, `*.crt`, `.env`, `implement/certs/out/`, `implement/secrets/`, `implement/pentest/evidence/` hay `implement/pentest-results/raw/`.
- [x] **Sắp xếp tài liệu nghiên cứu:** Các bản nháp lý thuyết, `layout.md`, `notes.md` và SVG rời đã được lưu trữ gọn vào [Docs/research/](research/README.md).
- [ ] **Hoàn thiện cuối trước buổi chấm:** Điền tên/MSSV vào [Pentest-Report.md](Pentest-Report.md), dựng 11 slide theo dàn ý Mục 6 và diễn tập 5 phút demo theo bộ Q&A trong [TestSSL-Runbook-and-Defense-QA.md](TestSSL-Runbook-and-Defense-QA.md).
