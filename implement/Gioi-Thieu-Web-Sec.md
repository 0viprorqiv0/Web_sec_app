# Web-Sec – Cổng sinh viên thực hành SSL/TLS

Web-Sec là một cổng sinh viên chạy trên máy cá nhân để minh họa cách HTTPS bảo vệ dữ liệu đăng nhập và đăng ký học phần. Sinh viên dùng một địa chỉ duy nhất, [https://localhost](https://localhost), dù phía sau có hai máy chủ web cùng phục vụ.

Tình huống chính của đồ án là **hai sinh viên cùng đăng ký chỗ cuối của một lớp**. Nếu máy chủ vừa xử lý đăng nhập tạm dừng, sinh viên có phải đăng nhập lại không? Nếu cả hai cùng bấm đăng ký, ai nhận được chỗ? Web-Sec cho phép quan sát câu trả lời trên giao diện, trong nhật ký và trong cơ sở dữ liệu.

## Sinh viên làm được gì?

| Màn hình | Thao tác và kết quả |
|---|---|
| Đăng nhập | Đăng nhập chung. Hệ thống mở trang tổng quan theo vai trò sinh viên hoặc quản trị viên. |
| Thời khóa biểu | Xem mã học phần, tên môn, thứ, giờ học và mã biên nhận của từng lớp đã đăng ký. |
| Đăng ký học phần | Xem số chỗ còn lại, chọn lớp và nhận biên nhận. Lớp đã đăng ký có liên kết đến biên nhận, lớp đầy hiển thị thông báo hết chỗ. |

Sinh viên có thể đăng xuất từ thanh điều hướng. Phiên đăng nhập có hiệu lực trong 30 phút kể từ lúc đăng nhập và kết thúc sớm nếu sinh viên đăng xuất.

## Quản trị viên theo dõi đăng ký thế nào?

Tại **Quản lý đăng ký**, trang đầu tự kiểm tra thay đổi mỗi hai giây. Các số tổng phản ánh toàn bộ lịch sử. Mỗi trang hiển thị tối đa 50 lượt. Mở chi tiết một lượt để xem thời gian xử lý, nhánh Portal và biên nhận nếu có. Bộ lọc theo sinh viên, lớp, ngày và kết quả cùng chức năng xuất CSV áp dụng cho trang đang xem. Các lượt bị từ chối được ghi nhận từ khi nâng cấp. Trang nhật ký còn ghi các thao tác quản trị, đăng nhập và đăng xuất.

Sinh viên có thể xem lại lịch sử cá nhân, hủy lớp còn mở và đổi mật khẩu trong hồ sơ. Một lượt hủy trả lại chỗ cho lớp và giữ biên nhận cũ trong lịch sử.

## Một yêu cầu đi qua hệ thống như thế nào?

Docker Compose chạy sáu dịch vụ trên cùng một máy. Hai nhánh dùng chung mã nguồn Flask và cùng đọc, ghi vào PostgreSQL.

```mermaid
flowchart TD
    Browser["Trình duyệt · https://localhost"] -->|"Kết nối HTTPS"| LB["HAProxy"]
    LB -->|"Chuyển tiếp TLS"| N["Nginx"]
    LB -->|"Chuyển tiếp TLS"| A["Apache"]
    N -->|"HTTP qua Unix socket A"| PA["Portal A · Flask và Gunicorn"]
    A -->|"HTTP qua Unix socket B"| PB["Portal B · Flask và Gunicorn"]
    PA -->|"mTLS"| DB[("PostgreSQL")]
    PB -->|"mTLS"| DB
```

1. **HAProxy chọn nhánh.** Với mỗi kết nối HTTPS mới, HAProxy lần lượt chọn một nhánh đang sẵn sàng và chuyển tiếp dữ liệu mã hóa. Nhiều yêu cầu trên cùng một kết nối có thể cùng đi qua một nhánh.
2. **Nginx hoặc Apache xử lý HTTPS.** Cả hai dùng chung chứng chỉ tự ký cho tên `localhost`. Máy chủ được chọn giải mã yêu cầu rồi chuyển HTTP đến Portal tương ứng qua một Unix socket riêng.
3. **Portal xử lý nghiệp vụ.** Flask xác định sinh viên từ phiên đăng nhập, truy vấn lịch hoặc xử lý đăng ký, rồi tạo trang HTML trả về trình duyệt qua cùng nhánh.
4. **PostgreSQL lưu trạng thái chung.** Mỗi Portal dùng chứng chỉ riêng để kết nối đến cơ sở dữ liệu. Với TLS hai chiều (mTLS), Portal xác minh máy chủ `db`, còn PostgreSQL xác minh danh tính `portal_a` hoặc `portal_b`.

## Khi hai sinh viên cùng chọn IT303

Trên dữ liệu mới khởi tạo, SV001 đã học IT101, SV002 đã học IT205 và lớp IT303 – An toàn ứng dụng web chỉ có một chỗ trống. Cả hai sinh viên có thể cùng thấy nút **Đăng ký** vì họ mở trang trước khi có người nhận chỗ.

Khi xử lý đăng ký, Portal khóa bản ghi của lớp trong giao dịch PostgreSQL, kiểm tra đăng ký đã có và đếm lại sĩ số. Giao dịch nhận được chỗ cuối sẽ tạo một biên nhận. Giao dịch của sinh viên còn lại sẽ thấy lớp đã đầy. Nếu người đã đăng ký gửi lại yêu cầu, hệ thống trả đúng mã biên nhận cũ.

Nếu một nhánh dừng, HAProxy sẽ loại nhánh đó khỏi danh sách phục vụ sau các lần kiểm tra trạng thái thất bại. Kết nối đang mở có thể bị gián đoạn. Khi trình duyệt kết nối lại qua nhánh kia, Portal vẫn nhận ra sinh viên nếu phiên trong PostgreSQL còn hiệu lực.

Qua tình huống này có thể phân biệt ba vai trò. **TLS** bảo vệ dữ liệu trên đường truyền. **Phiên ứng dụng** duy trì trạng thái đăng nhập. **Giao dịch cơ sở dữ liệu** giữ cho sĩ số và biên nhận nhất quán.

## Hai chế độ thực hành

| Chế độ | Mục đích |
|---|---|
| Cổng sinh viên mặc định | Dùng đầy đủ chức năng qua HTTPS. Cổng HTTP chuyển hướng GET và HEAD sang HTTPS, từ chối POST. |
| Đối chứng HTTP và HTTPS | Gửi cùng mẫu `SV-DEMO` qua Nginx trên hai giao thức. Biểu mẫu không tạo phiên hay ghi đăng ký. |

Đây là môi trường thực hành cục bộ trên Windows, WSL 2 và Docker Desktop. Trình duyệt có thể cảnh báo khi chưa tin cậy chứng chỉ tự ký. Hai nhánh dự phòng cho tầng web và ứng dụng, nhưng hệ thống vẫn phụ thuộc vào một HAProxy, một PostgreSQL và máy chạy Docker.

## Bắt đầu với dự án

- [Cài đặt và chạy thử](infra/README.md) hướng dẫn tạo chứng chỉ, khởi động dịch vụ và dùng tài khoản mẫu.
- [Kiểm tra thủ công](infra/tests/Manual-Testing.md) hướng dẫn quan sát từng màn hình và thử tình huống lớp còn một chỗ.
- [Kiểm thử tự động](infra/tests/README.md) hướng dẫn chạy pytest, Playwright và đọc báo cáo HTML.
- [Thiết kế hệ thống](System-Design.md) trình bày mô hình dữ liệu, sơ đồ tuần tự và tiêu chí nghiệm thu.
- [Báo cáo SSL/TLS](../Docs/Report.md) giải thích cơ sở lý thuyết của đồ án.
