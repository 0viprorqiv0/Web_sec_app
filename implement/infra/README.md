# Chạy cổng sinh viên

## Chạy nhanh cả giao diện và backend

Mở Docker Desktop, bật tích hợp Ubuntu WSL 2. Dùng bản mã nguồn trên ext4, có Docker Compose hỗ trợ `--wait`, OpenSSL 3 và curl. Từ thư mục gốc repo trong Ubuntu, chạy một lệnh duy nhất cho cả lần đầu và những lần sau.

```sh
sh start-web.sh
```

Nếu repo nằm ở `~/projects/Web_sec_app-pentest`, có thể chạy trực tiếp từ PowerShell.

```powershell
wsl.exe -d Ubuntu --cd '~' --exec sh projects/Web_sec_app-pentest/start-web.sh
```

Mở **[https://localhost:14443/login](https://localhost:14443/login)** khi script in địa chỉ. Dùng đúng URL HTTPS này. Cổng HTTP 14080 dùng cấu hình chuyển hướng mặc định về cổng 443 của Portal thường. Nếu chạy cả hai bản, dùng hồ sơ trình duyệt riêng để tránh dùng chung cookie trên `localhost`.

[Script](../../start-web.sh) tạo chứng chỉ khi chưa có `implement/secrets`, giữ nguyên bộ đã có và dừng nếu thiếu tệp. Compose dựng hai bản Flask cùng template, CSS và JavaScript, khởi động PostgreSQL, Nginx, Apache và HAProxy. Không cần chạy npm. Script xác minh chứng chỉ khi tải biểu mẫu đăng nhập, CSS và JavaScript. Với trình duyệt, đối chiếu dấu vân tay SHA-256 trước khi tin cậy chứng chỉ công khai `implement/secrets/web/cert.pem` trong hồ sơ lab.

Dự án `campusquick` dùng volume riêng. Các tài khoản cũ của dự án khác không tự chuyển sang. Dùng quy trình nhận thông tin đăng nhập bên dưới với tùy chọn `-p campusquick` sau `docker compose`. Không gửi mật khẩu, cookie hay khóa riêng vào báo cáo. Nếu nâng cấp dữ liệu cũ, sao lưu và làm theo mục migration trước khi chạy phiên bản mới.

Từ gốc repo, xem trạng thái và kiểm tra hai dòng `Server tls/a is UP`, `Server tls/b is UP` của lần khởi động hiện tại.

```sh
docker compose -p campusquick -f implement/infra/compose.yaml ps
docker compose -p campusquick -f implement/infra/compose.yaml logs --tail 20 lb
```

Kiểm tra sau khi cập nhật mã nguồn bằng cách chạy lại cùng lệnh khởi động. Xác nhận cả sáu dịch vụ vẫn hoạt động, chứng chỉ giữ nguyên và ba đường dẫn dưới đây trả về HTTP 200 với kiểu nội dung HTML, CSS và JavaScript tương ứng.

```sh
for path in login static/style.css static/app.js; do
    curl -q --noproxy localhost --cacert implement/secrets/web/cert.pem --fail -sS \
        -o /dev/null -w "$path %{http_code} %{content_type}\n" "https://localhost:14443/$path"
done
```

Dừng riêng bản chạy nhanh và giữ dữ liệu.

```sh
docker compose -p campusquick -f implement/infra/compose.yaml stop
```

## Chạy thủ công trên cổng 80 và 443

Trong Ubuntu WSL 2, bật tích hợp Docker Desktop và chạy từ thư mục gốc repo. Cần OpenSSL, Docker Compose và Python 3 cho các bài kiểm tra.

```sh
cd implement
sh web/certs.sh
docker compose -f infra/compose.yaml up -d --build
docker compose -f infra/compose.yaml logs lb
```

Chỉ chạy bước tạo chứng chỉ lần đầu. Script dừng nếu đã có thư mục secrets. Đợi HAProxy báo cả hai nhánh UP. Mở [trang đăng nhập](https://localhost/login). Khi tạo volume mới, PostgreSQL sinh mật khẩu riêng cho SV001 và SV002. Người quản lý lab có thể đọc tệp khởi tạo qua `docker compose -f infra/compose.yaml exec -u postgres db cat /var/lib/postgresql/students.local` trên terminal riêng. Không gửi nội dung vào chat, log hoặc Git. Đổi mật khẩu sau khi đăng nhập rồi loại bỏ bản khởi tạo theo quy trình quản lý bí mật của lab. Volume cũ giữ nguyên mật khẩu hiện tại và không có tệp này. Dùng hai hồ sơ trình duyệt riêng để đăng ký IT303.

Trình duyệt sẽ cảnh báo nếu chưa tin cậy chứng chỉ tự ký. Dùng bản công khai `secrets/web/cert.pem` trong hồ sơ lab sau khi đối chiếu dấu vân tay SHA-256 với đầu ra lúc tạo. Kiểm tra riêng bằng curl mà không thay đổi kho tin cậy hệ thống bằng lệnh dưới đây.

```sh
curl --cacert secrets/web/cert.pem https://localhost/login
```

## Portal Student và Admin

Đăng nhập ở https://localhost/login. Student mở /dashboard và Admin mở /admin. Giao diện dùng mẫu [Web-Sec University Portal](https://stitch.withgoogle.com/projects/11273829321670690819), ảnh gốc Stitch và Be Vietnam Pro cục bộ. Đăng nhập và đổi mật khẩu dùng chung hạn mức 10 lượt mỗi phút cho mỗi tài khoản trên cả hai nhánh, gồm cả lượt thành công. Các bảng hiển thị dữ liệu thật của học kỳ 1 năm 2026–2027.

Với mọi volume cũ, sao lưu trước, tạm ngưng ghi và chạy migration từ `implement` trước khi khởi động bản portal mới. Volume mới tự chạy migration khi khởi tạo.

```sh
docker compose -f infra/compose.yaml exec -T -u postgres db psql -X -d campus -f /config/upgrade.sql
docker compose -f infra/compose.yaml up -d --build --no-deps portal_a portal_b
docker compose -f infra/compose.yaml restart nginx apache
docker compose -f infra/compose.yaml restart lb
```

Migration chạy trong transaction. Nếu lịch cũ không theo dạng `Thứ 2 · 07:30 – 09:30` hoặc ngoài 07:00–17:30, dừng cập nhật và đối chiếu dữ liệu trước khi thử lại. Không xóa volume. Nếu cần quay lại, dùng bản sao lưu và image tương ứng.

Migration giữ đăng ký cũ, tạo lịch sử từ các biên nhận hiện có và bổ sung IT304 đến IT308. Các lượt bị từ chối trước khi nâng cấp không có dữ liệu để phục dựng.

Tạo quản trị viên một lần bằng `python3 database/admin.py` khi DB đã chạy. Trên Windows dùng `py -3.11 database/admin.py`. Tài khoản ADMIN có mật khẩu ngẫu nhiên trong `secrets/admin.local.md`. Đổi mật khẩu qua menu tài khoản sau khi đăng nhập. File này chỉ chứa mật khẩu khởi tạo, không đồng bộ khi đổi mật khẩu. Không chia sẻ file.

- Student xem lịch tuần, chọn lớp trong /sections, xác nhận đăng ký hoặc hủy khi lớp còn mở. /history giữ cả biên nhận cũ.
- Admin xem /admin/registrations. Trang đầu kiểm tra thay đổi mỗi 2 giây, tạm ngừng cập nhật khi đang lọc hoặc mở hộp thoại. Lịch sử, danh sách sinh viên và danh sách sinh viên theo lớp hiển thị 50 dòng mỗi trang. Bộ lọc và CSV áp dụng trên trang đang xem. Các số tổng lấy từ toàn bộ lịch sử.
- /admin/demo giới hạn thao tác trên hai sinh viên mẫu. Đọc phạm vi trước khi xác nhận vì việc đặt lại có thể làm mất chỗ đăng ký. Không dùng trên dữ liệu chính thức.
- Đây là lab cục bộ một học kỳ, không tích hợp Grafana. Các bài kiểm thử tạo tài khoản quản trị riêng trong dự án campusqa tạm.

## Kiểm tra

Chạy từ implement, dừng các lượt sử dụng khác khi đo chuyển nhánh và sao lưu.

```sh
python3 infra/check.py
python3 infra/failover.py
sh database/verify-restore.sh
```

- check.py và failover.py hỏi mật khẩu qua terminal ẩn ký tự. check.py dùng chỗ cuối IT303 và giữ lại biên nhận. Chạy một lần khi cả hai sinh viên chưa đăng ký IT303.
- failover.py tạm dừng web server đã phục vụ đăng nhập rồi khởi động lại. Đợi hai nhánh UP trước bài tiếp theo.
- verify-restore.sh lưu bản sao vào secrets, bỏ dữ liệu phiên và khôi phục vào DB riêng có tên theo thời điểm chạy. Chạy khi đã tạm ngưng ghi. Script so số hàng và checksum hồ sơ, học phần, đăng ký, lịch sử, thống kê, đồng thời xác nhận cả phiên và bộ đếm xác thực đều trống. Checksum dùng để phát hiện sai lệch dữ liệu do phục hồi. Bản sao dùng các vai trò đã tạo trong cùng cụm PostgreSQL.

## Cấu trúc mã

- `portal/app.py` đăng ký Blueprint, hook và error handler. Các module trong `portal/campus/` xử lý xác thực, validation, quy tắc đăng ký, truy vấn và phản hồi.
- `portal/requirements.txt` nêu phạm vi phiên bản. Docker build dùng `portal/requirements.lock` để cố định phiên bản và chạy `pip check`. Cập nhật đồng thời hai file khi thay dependency.
- `database/upgrade.sql` chứa migration và các hàm PostgreSQL. Dùng cùng phiên bản với mã portal. Sau khi đổi cấu hình log, cần nạp lại cả Nginx và Apache để nhận định dạng mới.

## Chế độ đối chứng

```sh
MODE=demo docker compose -f infra/compose.yaml up -d
```

Mở /login qua HTTP và HTTPS trên localhost trong hồ sơ lab riêng. Chỉ gửi SV-DEMO. Cả hai lượt qua Nginx. Chạy lại lệnh sau để trở về cổng sinh viên.

```sh
docker compose -f infra/compose.yaml up -d
```

## Pentest TLS bằng testssl.sh

Quy trình và cách đọc kết quả ở [infra/pentest/README.md](pentest/README.md). Lượt nhanh để kiểm tra công cụ, không thay cho lượt đầy đủ:

```sh
python3 infra/pentest/run.py --phase all --quick --rounds 1
```

Kết quả nằm trong `pentest/evidence/<UTC>/` với `40-report.md`, `40-findings.csv` và bằng chứng từng nhánh. Không dùng `--phone-out`; thư mục bằng chứng không chứa khóa riêng hay cookie.

Dừng bằng `docker compose -f infra/compose.yaml down`. Dữ liệu nằm trên volume records. SQL khởi tạo chỉ chạy trên volume trống.

## Kết quả chạy cục bộ ngày 16/12/2026

HAProxy 3.4.9, Nginx 1.30.9, Apache 2.4.72, Flask 3.1.3, Gunicorn 26.2.0, SQLAlchemy 2.0.59, Psycopg 3.3.10 và PostgreSQL 18.7.

| Tiêu chí | Quan sát |
|---|---|
| WS-01 | Đăng nhập qua một nhánh, tải lịch qua nhánh kia thành công. PostgreSQL ghi nhận TLS 1.3 với hai CN portal_a và portal_b. |
| WS-02 | curl từ chối chứng chỉ chưa tin cậy, nhận 200 khi tin cậy trên localhost và báo sai SAN với 127.0.0.1. |
| WS-03 | Hai lượt POST mẫu qua Nginx trả 200, cùng nội dung và không có Set-Cookie. |
| HA-01 | Sau khi dừng Nginx, ba lượt liên tiếp qua Apache thành công sau 3,49 giây trong một lần đo. HAProxy dùng timeout connect 350 ms và fastinter 500 ms. |
| DATA-01, DATA-02 | Một lượt 200, một lượt 409. Gửi lại trả cùng UUID. |
| DATA-03 | Bản phục hồi có cùng biên nhận, sĩ số 1/30, 1/25, 1/1 và không có phiên. |

Các phép đo dùng máy khách dòng lệnh. HAProxy kiểm tra /readyz qua cổng nội bộ 8443. Cổng công khai 443 chỉ phục vụ ứng dụng.
