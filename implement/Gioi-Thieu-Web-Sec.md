# Web-Sec – Cổng sinh viên thực hành SSL/TLS

Web-Sec là một cổng sinh viên chạy trên máy cá nhân để minh họa cách HTTPS bảo vệ dữ liệu đăng nhập và đăng ký học phần. Sinh viên dùng một địa chỉ duy nhất, [https://localhost](https://localhost), dù phía sau có hai máy chủ web cùng phục vụ.

Tình huống chính của đồ án là **hai sinh viên cùng đăng ký chỗ cuối của một lớp**. Nếu máy chủ vừa xử lý đăng nhập tạm dừng, sinh viên có phải đăng nhập lại không? Nếu cả hai cùng bấm đăng ký, ai nhận được chỗ? Web-Sec cho phép quan sát câu trả lời trên giao diện, trong nhật ký và trong cơ sở dữ liệu.

## Sinh viên sử dụng cổng như thế nào?

Sau khi [đăng nhập](https://localhost/login), sinh viên vào trang tổng quan. Trên bộ dữ liệu mẫu mới, học kỳ 1 năm học 2026–2027 có tám học phần. Lịch và số chỗ thay đổi theo giao dịch của người dùng.

| Màn hình | Việc bạn có thể làm |
|---|---|
| [Tổng quan](https://localhost/dashboard) | Xem số học phần đã đăng ký, tổng tín chỉ, số buổi học và các lớp còn một chỗ. |
| [Thời khóa biểu](https://localhost/timetable) | Chuyển giữa lịch tuần và danh sách để đối chiếu ngày, giờ và biên nhận. |
| [Đăng ký học phần](https://localhost/sections) | Tìm lớp, xem số chỗ và lớp bị trùng lịch, xác nhận đăng ký hoặc hủy khi lớp còn mở. |
| [Lịch sử](https://localhost/history) | Xem cả lượt thành công, lượt bị từ chối và lượt hủy. Biên nhận cũ vẫn tra cứu được sau khi hủy. |
| [Hồ sơ](https://localhost/profile) | Xem thông tin cá nhân và đổi mật khẩu. Khi đổi thành công, các phiên khác của tài khoản hết hiệu lực. |

Ví dụ, SV001 đã học IT101 vào thứ Hai từ 07:30 đến 09:30. IT306 học cùng khung giờ nên trang đăng ký hiển thị **Trùng lịch** với IT101 dù IT306 vẫn còn chỗ.

## Quản trị viên làm được gì?

Quản trị viên dùng cùng trang đăng nhập và được chuyển đến [trang quản trị](https://localhost/admin). Từ đây, quản trị viên có thể thêm hoặc cập nhật sinh viên, khóa tài khoản, quản lý lịch học, tín chỉ, sức chứa và trạng thái mở lớp. Mỗi lớp có danh sách sinh viên và lịch sử giao dịch riêng.

Tại [Quản lý đăng ký](https://localhost/admin/registrations), trang đầu kiểm tra thay đổi mỗi hai giây. Việc cập nhật tạm dừng khi người dùng bấm **Tạm dừng**, chuyển sang thẻ khác, mở hộp thoại hoặc đang thao tác trong bộ lọc. Các số tổng tính trên toàn bộ lịch sử. Bộ lọc và tệp CSV chỉ bao gồm dữ liệu trên trang đang xem, tối đa 50 dòng. [Nhật ký](https://localhost/admin/logs) còn ghi hoạt động quản trị, đăng nhập và đăng xuất.

Cả hai vai trò đều dùng phiên có thời hạn 30 phút kể từ khi đăng nhập. Đăng xuất kết thúc phiên hiện tại ngay cả khi lần truy cập kế tiếp đi qua nhánh khác.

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
3. **Portal xử lý nghiệp vụ.** Flask xác định tài khoản và vai trò từ phiên đăng nhập, truy vấn lịch hoặc xử lý đăng ký, rồi tạo trang HTML trả về trình duyệt qua cùng nhánh.
4. **PostgreSQL lưu trạng thái chung.** Mỗi Portal dùng chứng chỉ riêng để kết nối đến cơ sở dữ liệu. Với TLS hai chiều (mTLS), Portal xác minh máy chủ `db`, còn PostgreSQL xác minh danh tính `portal_a` hoặc `portal_b`.

## Khi hai sinh viên cùng chọn IT303

Trên dữ liệu mới khởi tạo, SV001 đã học IT101, SV002 đã học IT205 và lớp IT303 – An toàn ứng dụng web chỉ có một chỗ trống. Cả hai sinh viên có thể cùng thấy nút **Đăng ký** vì họ mở trang trước khi có người nhận chỗ.

Khi xử lý đăng ký, Portal khóa bản ghi của lớp trong giao dịch PostgreSQL, kiểm tra đăng ký đã có và đếm lại sĩ số. Giao dịch nhận được chỗ cuối sẽ tạo một biên nhận. Giao dịch của sinh viên còn lại sẽ thấy lớp đã đầy. Nếu sinh viên gửi lại yêu cầu khi đăng ký vẫn còn hiệu lực, hệ thống trả cùng mã biên nhận. Vì vậy, quản trị viên có thể thấy nhiều lượt yêu cầu nhưng chỉ một sinh viên trong danh sách IT303. Sau khi hủy, sinh viên phải đăng ký lại nếu muốn nhận chỗ và sẽ có biên nhận mới khi thành công.

Nếu một nhánh dừng, HAProxy sẽ loại nhánh đó khỏi danh sách phục vụ sau các lần kiểm tra trạng thái thất bại. Kết nối đang mở có thể bị gián đoạn. Khi trình duyệt kết nối lại qua nhánh kia, Portal vẫn nhận ra sinh viên nếu phiên trong PostgreSQL còn hiệu lực.

Qua tình huống này có thể phân biệt ba vai trò. **TLS** bảo vệ dữ liệu trên đường truyền. **Phiên ứng dụng** duy trì trạng thái đăng nhập. **Giao dịch cơ sở dữ liệu** giữ cho sĩ số và biên nhận nhất quán.

## Hai chế độ thực hành và trang quản lý dữ liệu mẫu

| Chế độ | Mục đích |
|---|---|
| Cổng sinh viên mặc định (`MODE=portal`) | Dùng đầy đủ chức năng qua HTTPS. Cổng HTTP chuyển hướng GET và HEAD sang HTTPS, từ chối POST. |
| Đối chứng HTTP và HTTPS (`MODE=demo`) | Gửi cùng mẫu `SV-DEMO` qua Nginx trên hai giao thức. Biểu mẫu không tạo phiên hay ghi đăng ký. |

**Trang [Dữ liệu mẫu](https://localhost/admin/demo) thuộc chế độ Portal.** Thao tác **Đặt lại IT303** hủy đăng ký IT303 của SV001 và SV002. **Khôi phục mẫu** còn sắp lại IT101 và IT205 cho hai sinh viên, đồng thời mở IT303 với sức chứa một người nếu các ràng buộc cho phép. Cả hai thao tác giữ lịch sử và yêu cầu nhập `IT303` để xác nhận. Chỉ dùng khi nhóm đồng ý thay đổi dữ liệu thực hành.

Đây là môi trường thực hành cục bộ trên Windows, WSL 2 và Docker Desktop. Trình duyệt có thể cảnh báo khi chưa tin cậy chứng chỉ tự ký. Hai nhánh dự phòng cho tầng web và ứng dụng, nhưng hệ thống vẫn phụ thuộc vào một HAProxy, một PostgreSQL và máy chạy Docker.

## Bắt đầu với dự án

- [Cài đặt và chạy thử](infra/README.md) hướng dẫn tạo chứng chỉ, khởi động dịch vụ và dùng tài khoản mẫu.
- [Kiểm tra thủ công](infra/tests/testing.md#thu-cong) hướng dẫn quan sát từng màn hình và thử tình huống lớp còn một chỗ.
- [Phiếu kết quả](infra/tests/Test-Run.csv) phân biệt bộ 34 ca gốc và 58 ca mở rộng. Một số ca cùng kiểm tra một hành vi.
- [Kiểm thử tự động](infra/tests/README.md) hướng dẫn chạy pytest, Playwright và đọc báo cáo HTML.
- [Thiết kế hệ thống](System-Design.md) trình bày mô hình dữ liệu, sơ đồ tuần tự và tiêu chí nghiệm thu.
- [Báo cáo SSL/TLS](../Docs/Report.md) giải thích cơ sở lý thuyết của đồ án.
