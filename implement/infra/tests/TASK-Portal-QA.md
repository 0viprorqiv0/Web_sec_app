# Phiếu giao việc — Kiểm thử chức năng Student Portal

- **Phụ trách** · 01 thành viên: ____________________
- **Ngày kiểm thử** · ____________________
- **Phiên bản ứng dụng** · ____________________

## Mục tiêu

Xác nhận sinh viên có thể đăng nhập, xem lịch học, đăng ký học phần và đăng xuất trên Portal. Chỉ thực hiện các ca giao diện và chức năng trong phạm vi dưới đây bằng tài khoản và dữ liệu mẫu.

## Chuẩn bị

Hai tệp dưới đây nằm trong bản làm việc cục bộ của nhóm tại `implement/infra/tests/`. Nếu chỉ có bản tải từ GitHub, hãy nhận hai tệp này từ người giao việc.

- [ ] Đọc phần thao tác giao diện trong `manual-fast.md`.
- [ ] Sao chép `Test-Run-0-1.1.csv` thành `Test-Run-Portal-YYYY-MM-DD.csv`. Giữ nguyên bản gốc vì đã có kết quả từ lượt trước.
- [ ] Trong bản sao, chỉ giữ các dòng thuộc phạm vi được giao. Giữ nguyên ID, tiêu đề cột và kết quả mong đợi. Đặt lại các cột kết quả thực tế, trạng thái và ghi chú cho lượt mới.

## Công việc

| Hoàn thành | Chức năng | Nội dung cần xác nhận |
|:---:|---|---|
| ☐ | Đăng nhập | Biểu mẫu hiển thị đầy đủ. Sau khi đăng nhập, trang sinh viên hiển thị đúng tài khoản mẫu. |
| ☐ | Lịch học | Đối chiếu tên học phần, ngày và giờ học với dữ liệu mẫu. Tải lại trang và kiểm tra lịch vẫn hiển thị đúng. |
| ☐ | Đăng ký học phần | Chọn lớp mẫu còn chỗ, xác nhận đăng ký rồi đối chiếu biên nhận với lịch học và lịch sử đăng ký. |
| ☐ | Đăng xuất | Đăng xuất rồi mở lại trang sinh viên. Ứng dụng yêu cầu đăng nhập lại. |

## Ghi kết quả

Ghi điều quan sát được vào **Kết quả thực tế**. Chọn **Trạng thái** theo bảng dưới đây. Trong **Ghi chú**, ghi tên ảnh minh chứng hoặc mô tả ngắn lý do chưa hoàn tất.

| Trạng thái | Khi sử dụng |
|---|---|
| Đạt (PASS) | Đã thực hiện và kết quả khớp mong đợi. |
| Không đạt (FAIL) | Đã thực hiện và thấy sai khác. Ghi bước xảy ra lỗi, kết quả mong đợi và kết quả thực tế. |
| Bị chặn (BLOCKED) | Thiếu điều kiện để hoàn tất. Ghi rõ điều kiện còn thiếu. |
| Chờ xác minh | Chưa thực hiện hoặc chưa đủ minh chứng để kết luận. |

## Bàn giao

- [ ] Bản CSV của lượt mới, mỗi ID chỉ tính một lần.
- [ ] Thư mục ảnh đặt tên theo mẫu `<ID>-01.png`. Che dữ liệu cá nhân, mật khẩu và cookie trước khi chia sẻ.
- [ ] Tổng số ca được giao và số ca theo từng trạng thái. Tổng bốn trạng thái phải bằng số ID được giao.
- [ ] Danh sách lỗi và trở ngại còn tồn tại, kèm ID tương ứng để nhóm kiểm tra lại.
