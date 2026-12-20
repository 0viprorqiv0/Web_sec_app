# Student Portal · Web Security & Pentest

Cổng sinh viên cho phép xem lịch học, đăng ký học phần và tra cứu lịch sử đăng ký. HAProxy chuyển kết nối HTTPS đến Nginx hoặc Apache. Hai bản Flask phục vụ cả giao diện và backend, dùng chung PostgreSQL qua mTLS.

Đồ án Web Security trình bày cách triển khai HTTPS. Báo cáo Pentest tập trung vào cấu hình TLS của hai máy chủ web.

## Chạy nhanh

Cần Docker Desktop tích hợp Ubuntu WSL 2, Git, Docker Compose hỗ trợ `--wait`, OpenSSL 3 và curl. Lần đầu, tải nhánh `pentest` trong **Ubuntu** vào hệ thống tệp Linux, bên ngoài `/mnt/c`.

```sh
mkdir -p ~/projects
git clone --branch pentest https://github.com/0viprorqiv0/Web_sec_app.git ~/projects/Web_sec_app-pentest
```

**Mỗi lần chạy**, dùng một lệnh trong PowerShell, kể cả lần đầu sau khi tải mã nguồn.

```powershell
wsl.exe -d Ubuntu --cd '~' --exec sh projects/Web_sec_app-pentest/start-web.sh
```

Trong Ubuntu, có thể chạy `sh start-web.sh` từ gốc repo. Script tạo chứng chỉ lần đầu và khởi động cả sáu dịch vụ của dự án `campusquick`. Không cần chạy npm.

Mở **[https://localhost:14443/login](https://localhost:14443/login)**. Dùng đúng cổng 14443 vì bản chạy nhanh có dữ liệu riêng. Xem [cách xác minh chứng chỉ tự ký và nhận tài khoản mẫu](implement/infra/README.md) trước khi đăng nhập.

## Kiểm tra và dừng

Trong Ubuntu, kiểm tra trạng thái dịch vụ và tải trang đăng nhập qua HTTPS.

```sh
cd ~/projects/Web_sec_app-pentest
docker compose -p campusquick -f implement/infra/compose.yaml ps
curl -q --noproxy localhost --cacert implement/secrets/web/cert.pem --fail -sS \
  -o /dev/null -w 'HTTP %{http_code}\n' https://localhost:14443/login
```

- **Kết quả mong đợi** — 6 dịch vụ đang chạy, `db` báo `healthy` và trang đăng nhập trả `HTTP 200`.
- **Kiểm tra giao diện** — Đăng nhập bằng tài khoản mẫu, mở lịch học, tải lại trang rồi đăng xuất. Khi mở lại `/dashboard`, trình duyệt phải quay về trang đăng nhập.
- **Kiểm thử tự động** — Sau khi [cài môi trường pytest](implement/infra/tests/README.md) và kích hoạt môi trường ảo, chạy lệnh dưới đây từ gốc repo để kiểm tra trang đăng nhập trên dự án Docker riêng.

```sh
cd implement/infra/tests
python -m pytest -v test_flask.py::test_F01_login_page_and_head
```

Dừng bản chạy nhanh và giữ nguyên dữ liệu.

```sh
cd ~/projects/Web_sec_app-pentest
docker compose -p campusquick -f implement/infra/compose.yaml stop
```

## Tài liệu

| Chủ đề | Liên kết |
|---|---|
| Web Security | [Giới thiệu](implement/Gioi-Thieu-Web-Sec.md) · [Đề cương](https://github.com/0viprorqiv0/Web_sec_app/blob/006dd84/Docs/research/layout.md) · [Báo cáo](Docs/Report.md) · [Nghiên cứu](Docs/research/README.md) |
| Kiến trúc | [Thiết kế hệ thống](implement/System-Design.md) · [Công nghệ](implement/Tech-Stack.md) · [Việc còn lại](implement/TODO.md) |
| Kiểm thử Portal | [Hướng dẫn thủ công](implement/infra/tests/testing.md) · [Phiếu kết quả](implement/infra/tests/Test-Run.csv) |
| Pentest | [Đề cương](Docs/layout_pentest.md) · [Bản thảo](Docs/report_pentest.md) · [Báo cáo](Docs/Pentest-Report.md) · [Phạm vi](Docs/Pentest-Rules-of-Engagement.md) |

## Đóng góp

Tạo nhánh riêng, ghi rõ thay đổi và kết quả kiểm tra trong pull request vào `main`. Tuân thủ [quy tắc dự án](AGENTS.md), giữ định dạng LF và chỉ merge sau khi review. Không đưa mật khẩu, khóa riêng hoặc dữ liệu phiên vào Git.
