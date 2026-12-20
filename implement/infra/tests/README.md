# Kiểm thử tự động cổng sinh viên

[Hướng dẫn kiểm tra thủ công](testing.md#thu-cong)

Bộ pytest chạy trên Docker Compose riêng. Mỗi lượt tạo một dự án campusqa có tên ngẫu nhiên, chỉ mở 127.0.0.1 trên cổng 18080 và 18443. Các container dùng chung bản chứng chỉ lab đã tạo, có mạng và volume riêng. Dữ liệu mẫu được nạp từ database/init.sql. Kết thúc lượt chạy, pytest gỡ container, image ứng dụng tạm và volume của dự án thử. Không chạy hai lượt đồng thời vì chúng dùng chung cổng.

## Windows PowerShell

Mở Docker Desktop. Cần Python 3.11, Chrome và chứng chỉ theo [hướng dẫn lab](../README.md). Từ thư mục gốc repo, cài một lần như sau.

```powershell
Set-Location implement/infra/tests
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Chạy từ thư mục này. Pytest tự dựng lab và xuất report.html độc lập theo pytest.ini.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Để dùng Edge thay cho Chrome, đặt `$env:QA_BROWSER="msedge"` trước khi chạy. Nếu dùng Chromium do Playwright quản lý, cài bằng `.\.venv\Scripts\python.exe -m playwright install chromium` rồi đặt `$env:QA_BROWSER="chromium"`.

## Ubuntu hoặc WSL

Cần Docker Compose hỗ trợ !override, Python có venv và thư viện hệ thống cho Chromium. Đặt môi trường Python Linux riêng ngoài thư mục .venv của Windows.

```sh
cd implement/infra/tests
python3 -m venv ~/.venvs/campusqa
. ~/.venvs/campusqa/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -v
```

## Chọn phạm vi

Thêm tùy chọn vào lệnh pytest. Mỗi lượt ghi đè report.html. Dùng `--html=ten-khac.html` để giữ báo cáo trước.

| Tùy chọn | Nội dung |
|---|---|
| `-m browser` | Các ca cần Playwright, gồm cả chuyển nhánh trên trình duyệt |
| `-m "not operations"` | Bỏ các ca dừng dịch vụ, chuyển chế độ và khôi phục |
| `-k DB01` | Hai sinh viên tranh chỗ cuối, thử lại và đối chiếu sĩ số |
| `test_transport.py` | Đối chứng HTTP/HTTPS, chứng chỉ và hai kết nối DB |
| `--collect-only -q` | Liệt kê các lượt thử mà không dựng lab |

## Kiểm tra hai vai trò

`test_roles.py` kiểm tra màn hình trên desktop và điện thoại, thêm sinh viên, điều chỉnh sức chứa, hủy đăng ký, khôi phục mẫu và cập nhật kết quả giữa hai trình duyệt. Tài khoản quản trị của fixture chỉ tồn tại trong lab thử. Sau khi đăng nhập, helper kiểm tra trang tổng quan trước khi mở lịch dạng danh sách.

Mỗi test lấy lại trạng thái ban đầu từ schema riêng trong volume QA. Mật khẩu mẫu được sinh ngẫu nhiên và chỉ được dùng trong dự án thử. `test_rules.py` kiểm tra quy tắc lịch, route, validation, phân trang, chạy lại migration, giới hạn xác thực, thu hồi phiên khi đổi mật khẩu và đối chiếu log của hai nhánh.

## Đọc kết quả

Các tên hàm chứa mã từ [34 ca thủ công](testing.md#ca-goc). Một hàm có thể kiểm tra nhiều mã, một mã có thể chạy trên nhiều kích thước hoặc dịch vụ. Không cộng số hàm để kết luận số tiêu chí đạt. Báo cáo HTML có thời gian, kết quả và chi tiết lỗi. Phiếu [Test-Run.csv](Test-Run.csv) được giữ riêng cho kiểm thử thủ công.

- test_flask.py gọi Flask test client trong image ứng dụng. test_portal.py chạy trình duyệt thật. F07 điều chỉnh thời điểm hết hạn trên DB thử để tránh chờ 30 phút.
- test_transport.py xác minh chứng chỉ bằng Python SSL. Các bài giao diện dùng Chromium. Theo mặc định, fixture chuyển riêng các yêu cầu tới https://localhost:18443 qua Python HTTPSConnection, kiểm tra hostname và chứng chỉ web lab cho từng lượt, gồm cả chuyển hướng. Trình duyệt xử lý DOM, cookie và điều hướng. Cách này không kiểm tra kho tin cậy gốc của Chrome. Đặt `QA_NATIVE_TLS=1` để dùng TLS trực tiếp khi trình duyệt đã tin cậy chứng chỉ. TLS06 và TLS07 đọc trực tiếp thông số và chứng chỉ của kết nối. Kiểm tra cảnh báo bằng mắt và đối chiếu nhật ký vẫn làm thủ công.
- test_data.py chạy check.py với cờ --qa, kiểm tra kết quả đồng thời, gửi lại và so DB. DB02 chưa mô phỏng mất phản hồi đúng lúc commit. DB05 tạo DB phục hồi trong container tạm và so checksum hồ sơ, học phần, đăng ký, hoạt động và thống kê. Phiên cùng bộ đếm xác thực không được phục hồi.
- test_failover.py dừng từng dịch vụ thử, khởi động lại trong finally và đợi cả hai nhánh. Mốc đo bắt đầu khi lệnh dừng hoàn tất. Mỗi lượt dùng ba lần xem lịch liên tiếp trong 10 giây.
- UI01 kiểm tra tràn ngang ở ba kích thước. Cần nhìn trực tiếp để đánh giá độ dễ đọc và các thành phần che nhau.

Nếu có lỗi, mở dòng Failed hoặc Error trong HTML. Sửa nguyên nhân trước khi chạy lại. Nếu máy bị tắt giữa chừng, kiểm tra tên dự án bằng `docker compose ls` và chỉ dọn dự án campusqa của lượt bị gián đoạn.
