# Student Portal · Web Security & Pentest

Cổng sinh viên hỗ trợ xem lịch học, đăng ký học phần và tra cứu lịch sử. Đồ án minh họa cách triển khai HTTPS và cấu hình TLS trên Nginx và Apache.

## Chạy nhanh

<details>
<summary><strong>Lần đầu sử dụng · Chuẩn bị môi trường và tải mã nguồn</strong></summary>

Bật tích hợp Ubuntu WSL 2 trong Docker Desktop. Cần Git, Docker Compose hỗ trợ `--wait`, OpenSSL 3 và curl. Chạy trong Ubuntu để lưu mã nguồn trên ext4, ngoài `/mnt/c`.

```sh
mkdir -p ~/projects
git clone --branch pentest https://github.com/0viprorqiv0/Web_sec_app.git ~/projects/Web_sec_app-pentest
```

</details>

**PowerShell** · Khởi động giao diện, backend và cơ sở dữ liệu bằng một lệnh.

```powershell
wsl.exe -d Ubuntu --cd '~' --exec sh projects/Web_sec_app-pentest/start-web.sh
```

**Ubuntu** · Chạy `sh start-web.sh` tại thư mục gốc dự án.

Dùng địa chỉ do script hiển thị. Xem [hướng dẫn xác minh chứng chỉ và nhận tài khoản mẫu](implement/infra/README.md).

## Kiểm tra và dừng

Script tự kiểm tra trang đăng nhập, CSS và JavaScript qua HTTPS. Chạy các lệnh sau trong Ubuntu tại `~/projects/Web_sec_app-pentest`.

| Thao tác | Lệnh |
|---|---|
| Xem trạng thái | `docker compose -p campusquick -f implement/infra/compose.yaml ps` |
| Dừng và giữ dữ liệu | `docker compose -p campusquick -f implement/infra/compose.yaml stop` |

Khi hệ thống sẵn sàng, cả 6 dịch vụ đều chạy và `db` báo `healthy`.

<details>
<summary><strong>Kiểm thử giao diện và chạy pytest</strong></summary>

1. Đăng nhập bằng tài khoản mẫu, mở lịch học và tải lại trang. Lịch học vẫn phải hiển thị.
2. Đăng xuất rồi mở lại `/dashboard`. Trình duyệt phải quay về trang đăng nhập.

Để kiểm tra trang đăng nhập trên dự án Docker riêng, [cài và kích hoạt môi trường pytest](implement/infra/tests/README.md), rồi chạy trong Ubuntu.

```sh
cd ~/projects/Web_sec_app-pentest/implement/infra/tests
python -m pytest -v test_flask.py::test_F01_login_page_and_head
```

</details>

## Tài liệu

| Chủ đề | Liên kết |
|---|---|
| Web Security | [Giới thiệu](implement/Gioi-Thieu-Web-Sec.md) · [Đề cương](https://github.com/0viprorqiv0/Web_sec_app/blob/006dd84/Docs/research/layout.md) · [Báo cáo](Docs/Report.md) · [Nghiên cứu](Docs/research/README.md) |
| Kiến trúc | [Thiết kế hệ thống](implement/System-Design.md) · [Công nghệ](implement/Tech-Stack.md) · [Việc còn lại](implement/TODO.md) |
| Kiểm thử Portal | [Hướng dẫn thủ công](implement/infra/tests/testing.md) · [Phiếu kết quả](implement/infra/tests/Test-Run.csv) |
| Pentest | [Đề cương](Docs/layout_pentest.md) · [Bản thảo](Docs/report_pentest.md) · [Báo cáo](Docs/Pentest-Report.md) · [Phạm vi](Docs/Pentest-Rules-of-Engagement.md) |

<details>
<summary><strong>Kiến trúc và quy tắc đóng góp</strong></summary>

HAProxy chuyển kết nối HTTPS đến Nginx hoặc Apache. Hai bản Flask phục vụ giao diện và backend, dùng chung PostgreSQL qua mTLS.

Tạo nhánh riêng và ghi kết quả kiểm tra trong pull request vào `main`. Giữ định dạng LF, tuân thủ [quy tắc dự án](AGENTS.md) và chỉ merge sau khi review. Không đưa mật khẩu, khóa riêng hoặc dữ liệu phiên vào Git.

</details>
