# WebSecApp · Lab HTTPS

Website minh họa TLS với một tài khoản sinh viên giả lập. Nginx nhận HTTPS trên loopback, kết thúc TLS và chuyển yêu cầu tới Flask qua mạng Docker riêng. Không cần cơ sở dữ liệu hoặc dịch vụ bên ngoài khi hai image đã sẵn sàng.

[Thiết kế và sơ đồ](Ke-hoach-SSL-TLS.md) · [Kiểm thử](TESTING.md) · [Báo cáo](../Docs/websecapp/Report.md)

**Chọn cách chạy theo mục đích**

- Đăng nhập và xem thời khóa biểu → [Khởi động HTTPS](#bắt-đầu).
- Minh họa đăng nhập với cùng một tài khoản giả lập → [Thực hành HTTP và HTTPS](#thực-hành-http-và-https). Chạy `compare` ngay từ lần đầu nếu cần cả hai cổng.
- Tra nhanh các lệnh → [Chuyển chế độ](#chuyển-chế-độ).

## Chạy nhanh bằng start-web.sh

Mở Git Bash hoặc terminal Ubuntu ở thư mục gốc repo. Nếu dùng Git Bash trên máy Windows hiện tại, chạy `cd /c/Web_sec_app-pentest`. Đợi Docker Desktop sẵn sàng rồi chạy lệnh sau.

```sh
sh start-web.sh
```

Lệnh mặc định bật **cả hai cổng trên loopback** và tự chạy kiểm thử tích hợp. Trên PowerShell có Git for Windows, dùng `& "C:\Program Files\Git\bin\bash.exe" ./start-web.sh`.

1. Script đợi hai container sẵn sàng, kiểm tra chứng chỉ và biểu mẫu rồi in các địa chỉ truy cập.
2. Script chạy `check_lab.py --compare` để kiểm tra TLS 1.2/1.3, tên máy chủ, đăng nhập, lịch, đăng xuất, thu hồi phiên và sự tách biệt giữa HTTP và HTTPS.
3. **Đợi dòng `WebSecApp checks passed. Ready to sign in.`** rồi mới đăng nhập hoặc bắt đầu thu Wireshark. Kiểm thử dùng tài khoản mẫu nên có thể kết thúc phiên đang mở và tạo thêm lưu lượng.
4. Mở [HTTP mẫu](http://localhost:1001/demo/login), [HTTPS mẫu](https://localhost:1000/demo/login) hoặc [cổng sinh viên](https://localhost:1000/login). Nếu hai cổng đã mở, chuyển thẳng đến bước 2 của phần thực hành.

Nếu khởi động lỗi, script không chạy kiểm thử. Nếu kiểm thử lỗi, script trả mã lỗi và giữ container để kiểm tra. Dùng `sh start-web.sh status`, xử lý nguyên nhân rồi chạy lại `sh start-web.sh check --compare` mà không cần dựng lại lab. Chỉ dùng `sh start-web.sh check` khi đang chạy riêng HTTPS.

| Lệnh trong Git Bash hoặc Ubuntu | Khi sử dụng |
|---|---|
| `sh start-web.sh` hoặc `sh start-web.sh compare` | Bật demo hai cổng và tự kiểm thử cả HTTP lẫn HTTPS |
| `sh start-web.sh status` | Xem trạng thái container và cổng, không tạo lại phiên |
| `sh start-web.sh verify` | Kiểm tra chứng chỉ và trang đăng nhập HTTPS |
| `sh start-web.sh check --compare` | Kiểm thử tích hợp khi cả hai cổng đang mở. Lệnh này sử dụng tài khoản mẫu và kết thúc phiên cũ |
| `sh start-web.sh start` | Đóng cổng đối chứng HTTP, chạy và tự kiểm thử HTTPS |
| `sh start-web.sh check` | Kiểm thử tích hợp chỉ qua HTTPS |
| `sh start-web.sh stop` | Dừng hai container WebSecApp, giữ khóa |
| `sh start-web.sh --help` | Xem các lệnh hỗ trợ |

Nếu dùng [các lệnh Python](#chuyển-chế-độ) trực tiếp, `lab.py` kiểm tra mức sẵn sàng khi khởi động. Chạy `check_lab.py` riêng để kiểm thử tích hợp. `python websecapp/lab.py` không tham số vẫn chỉ bật HTTPS.

## Bắt đầu

Cần Python 3.11 trở lên có mô-đun ssl, OpenSSL 3, Docker Desktop chạy Linux containers hoặc Docker Engine và Compose hỗ trợ `up --wait`. Lần build đầu cần tải các gói trong [requirements.txt](app/requirements.txt). Các lệnh bên dưới chạy tại **thư mục gốc repo**. Trên Linux có thể dùng `python3` thay cho `python`.

Trên Windows, mở Docker Desktop và đợi Docker Engine sẵn sàng. Mở PowerShell tại thư mục dự án rồi kiểm tra môi trường. Nếu đã mở terminal ở `websecapp/`, dùng `cd ..` để quay về thư mục gốc.

```powershell
Set-Location C:\Web_sec_app-pentest
python --version
openssl version
docker compose version
docker info --format '{{.ServerVersion}}'
```

Nếu lệnh cuối không in phiên bản máy chủ, kiểm tra Docker Desktop trước khi chạy lab. Để chỉ mở HTTPS, chạy lệnh sau.

```sh
python websecapp/lab.py start
```

1. Đợi hai dịch vụ báo healthy và chương trình in dấu vân tay SHA-256 sau khi kiểm tra trang đăng nhập. Mở [trang đăng nhập](https://localhost:1000/login) bằng tên `localhost`.
2. Chứng chỉ máy chủ tự ký có thời hạn 30 ngày và SAN duy nhất là `DNS:localhost`. Trình duyệt chưa tin có thể cảnh báo. Đối chiếu dấu vân tay bằng lệnh bên dưới trước khi sử dụng hồ sơ trình duyệt lab có hỗ trợ tin cậy riêng chứng chỉ này. Không nhập khóa riêng vào trình duyệt, không tắt kiểm tra TLS. Nếu trình duyệt không hỗ trợ, chạy `check_lab.py` để kiểm tra bằng máy khách có phạm vi tin cậy riêng.
3. Dùng mã sinh viên `student01` và khóa demo trong `websecapp/.runtime/demo-key.txt`. Chỉ đọc tại máy của mình. Không đưa nội dung tệp lên Git, ảnh chụp hay báo cáo. Đăng nhập, xem thời khóa biểu, đăng xuất và thử mở lại `/timetable`.

```sh
openssl x509 -in websecapp/.runtime/tls/server.crt -noout -fingerprint -sha256 -dates -ext subjectAltName
python websecapp/check_lab.py
```

## Chuyển chế độ

| Lệnh | Tác dụng |
|---|---|
| `python websecapp/lab.py prepare` | Tạo bộ khóa khi chưa có, kiểm tra bộ đã có mà không bật Docker |
| `python websecapp/lab.py verify` | Kiểm tra danh tính, chứng chỉ đang phục vụ và biểu mẫu đăng nhập |
| `python websecapp/lab.py compare` | Khởi động hoặc tạo lại lab với HTTPS trên cổng 1000 và HTTP đối chứng trên cổng 1001 |
| `python websecapp/check_lab.py --compare` | Chạy kiểm thử tích hợp cả hai cổng, chỉ dùng tài khoản mẫu của lab |
| `python websecapp/lab.py start` | Trở lại HTTPS, bỏ công bố cổng 1001 |
| `python websecapp/lab.py stop` | Dừng và gỡ container của dự án Compose này, giữ bộ khóa |
| `docker compose -f websecapp/compose.yaml ps` | Xem trạng thái và cổng đang công bố |

## Thực hành HTTP và HTTPS

Mở hai biểu mẫu **Sign in** giống nhau và quan sát dữ liệu từ trình duyệt đến Nginx. Cả hai dùng tài khoản công khai `sample01` và mật khẩu mô phỏng dạng `LAB-…` do Flask tạo khi khởi động. Giá trị này dùng chung cho cả hai cổng trong cùng lượt chạy, có thể đổi sau khi khởi động lại. Hai trường được điền sẵn và khóa chỉnh sửa. Không dùng khóa của `student01` trong thí nghiệm.

### Bước 1. Bật hai cổng

```sh
python websecapp/lab.py compare
```

Lệnh này ghép [cấu hình chính](compose.yaml) với [cấu hình đối chứng](compose.compare.yaml). Nếu lab đang chạy, cứ chạy trực tiếp lệnh trên. Không cần chạy `stop` trước. Cả `compare` và `start` đều tạo lại hai container nên **phiên đăng nhập hiện tại sẽ kết thúc**. Bộ khóa hợp lệ trong `.runtime/` được dùng lại.

Đợi lệnh kết thúc và in dấu vân tay cùng các URL. Sau đó kiểm tra cổng thực tế.

```sh
docker compose -f websecapp/compose.yaml ps
```

Hai dịch vụ `nginx` và `portal` cần ở trạng thái `healthy`. Trong cột `PORTS` của Nginx, tìm cả hai ánh xạ sau.

| Ánh xạ trên máy chạy Docker | Trang cần mở | Chức năng |
|---|---|---|
| `127.0.0.1:1001->80/tcp` | [http://localhost:1001/demo/login](http://localhost:1001/demo/login) | Xem lịch mẫu trong phản hồi HTTP, không tạo phiên |
| `127.0.0.1:1000->443/tcp` | [https://localhost:1000/demo/login](https://localhost:1000/demo/login) | Tạo phiên HTTPS chỉ dùng cho lịch mẫu |

Hai cổng chỉ nhận kết nối từ máy chạy lab. Dòng `8000/tcp` của Flask là cổng nội bộ. Không cần mở thêm cổng `1002`.

### Bước 2. Đăng nhập ở hai tab

1. Dùng hồ sơ trình duyệt riêng cho lab, chưa đăng nhập vào cổng sinh viên. Mở hai đường dẫn trên. Xác minh chứng chỉ HTTPS như ở [phần bắt đầu](#bắt-đầu). Đối chiếu hai giá trị tại **Public sample account**. Nếu chúng khác nhau, tải lại hai tab.
2. Ở tab HTTP có nhãn đỏ **HTTP Plaintext · Unencrypted**, bấm **Sign In**. Phản hồi `200` hiển thị **Sample timetable** và **No session created**. Bấm **Back to sign in** để thử lại. Tải lại trang kết quả có thể gửi lại POST, không chứng minh đã có phiên.
3. Ở tab HTTPS có nhãn xanh, bấm **Sign In**. Máy chủ kiểm tra dữ liệu mẫu và CSRF, rồi chuyển hướng `303` đến `/demo/timetable`. Tải lại lịch để kiểm tra phiên. Chọn **DS → Sign Out** và mở lại đường dẫn lịch mẫu. Máy chủ chuyển về biểu mẫu demo.
4. Khi trình bày, phân biệt hai kết quả. TLS bảo vệ dữ liệu trên đường truyền. Việc cấp phiên ở HTTPS và không cấp phiên ở HTTP là chính sách do ứng dụng quyết định. Hai yêu cầu dùng cùng ID và mật khẩu mẫu, riêng HTTPS có thêm CSRF và cookie.

Đường dẫn cũ `/compare` chuyển tới `/demo/login` trên cùng giao thức. Đăng nhập bằng khóa riêng vẫn ở [https://localhost:1000/login](https://localhost:1000/login). Tài khoản mẫu không cấp quyền vào `/timetable`.

### Bước 3. Quan sát bằng Wireshark nếu cần minh họa

Nếu đã thử bước 2, mở lại hai trang đăng nhập mẫu và lặp lại thao tác sau khi bắt đầu thu. Chỉ thu trên giao diện loopback của máy chạy trình duyệt. Trên Windows chọn **Npcap Loopback Adapter**. Trên Linux thường là `lo`. Không thu trên chặng Nginx đến Flask vì chặng đó dùng HTTP cho cả hai trường hợp.

1. Trước khi bắt đầu, đặt **Capture Filter** là `host 127.0.0.1 and (tcp port 1000 or tcp port 1001)`. Không nạp khóa phiên TLS.
2. Bắt đầu thu rồi bấm **Sign In** ở HTTP, sau đó ở HTTPS. Ghi thời điểm, kiểm tra lịch ở hai tab và dừng thu. Để quan sát cả bắt tay TLS, bắt đầu thu trước khi mở kết nối HTTPS mới.
3. Dùng từng **Display Filter** trong bảng. Nếu Wireshark chỉ hiển thị TCP ở cổng tùy chỉnh, chọn **Analyze → Decode As** và gán giao thức tương ứng cho từng cổng.

| Display Filter | Nội dung cần đối chiếu |
|---|---|
| `tcp.port == 1001` | Trong thân yêu cầu `POST /demo/login` đến Nginx, đối chiếu `student_id=sample01` và trường `password` với dữ liệu giả lập trên trang. Kiểm tra đúng chiều gửi vì HTML của trang đăng nhập cũng có dữ liệu mẫu. |
| `tcp.port == 1000` | Đối chiếu thời điểm đăng nhập và phản hồi với các bản ghi TLS. Khi không nạp khóa phiên, người quan sát không đọc được trực tiếp nội dung biểu mẫu. |

Nếu không thấy cả yêu cầu HTTP mẫu, kiểm tra lại giao diện thu và giao thức trên thanh địa chỉ. Chỉ riêng việc không tìm thấy chuỗi chưa đủ để kết luận về mã hóa. Khi chụp hình cho báo cáo, giữ số khung tin và cổng, che dữ liệu phiên nếu có.

### Bước 4. Kiểm tra tự động

Dừng thu Wireshark trước khi chạy kiểm thử vì bước này còn thực hiện đăng nhập bằng khóa riêng qua HTTPS.

```sh
python websecapp/check_lab.py --compare
```

`lab.py compare` bật hai cổng. `check_lab.py --compare` kiểm tra lab đang chạy. Chương trình xác minh chứng chỉ, thử TLS 1.2 và 1.3, kiểm tra quyền xem lịch, đăng xuất và đối chiếu hai luồng đăng nhập mẫu. Cuối lần chạy thành công sẽ có các dòng sau.

```text
HTTPS login, schedule, logout and access checks passed
HTTPS sample sign-in and logout passed
HTTP sample sign-in without session passed
```

### Bước 5. Đóng HTTP sau khi demo

Để vẫn dùng được trang đăng nhập, chuyển về HTTPS rồi kiểm tra lại danh sách cổng.

```sh
python websecapp/lab.py start
docker compose -f websecapp/compose.yaml ps
python websecapp/lab.py verify
```

Nginx chỉ còn công bố `127.0.0.1:1000->443/tcp`. Tải lại tab HTTP cũ sẽ không kết nối được với lab. Trang [đăng nhập HTTPS](https://localhost:1000/login) vẫn hoạt động và yêu cầu đăng nhập lại.

Nếu đã kết thúc buổi thực hành và muốn dừng cả hai dịch vụ, có thể chạy thẳng `python websecapp/lab.py stop` thay cho ba lệnh trên.

### Xử lý lỗi khi đối chứng

| Hiện tượng | Cách kiểm tra |
|---|---|
| Mở `http://localhost:1001/` hoặc `/login` nhận 404 | Dùng [trang đăng nhập mô phỏng](http://localhost:1001/demo/login). Đường dẫn đăng nhập bằng khóa riêng chỉ có trên HTTPS. |
| Cổng 1001 báo từ chối kết nối | Kiểm tra `docker compose -f websecapp/compose.yaml ps`. Nếu chỉ thấy 1000, chạy lại `python websecapp/lab.py compare`. |
| Trình duyệt chuyển sang `https://localhost:1001` | Cổng 1001 chỉ nhận HTTP. Nếu trình duyệt tự nâng cấp kết nối, dùng bộ kiểm thử ở bước 4 để kiểm chứng hai giao thức. Ghi rõ máy khách đã dùng. |
| HTTPS báo lỗi tên máy chủ | Dùng `https://localhost:1000` thay cho địa chỉ IP. Chứng chỉ chỉ có SAN `DNS:localhost`. |
| Docker báo cổng đã được sử dụng | Trên PowerShell, chạy `Get-NetTCPConnection -LocalPort 1000,1001 -State Listen` để xem PID đang giữ cổng. Kiểm tra dịch vụ sở hữu trước khi xử lý. |
| Hai container chưa healthy | Xem `docker compose -f websecapp/compose.yaml logs --tail 40 nginx portal`. Không công bố nhật ký thô hoặc nội dung thư mục `.runtime/`. |

## Giao diện Student Portal

Từ trang đăng nhập HTTPS, chọn **Try the sample sign-in** để mở luồng minh họa. Trên lịch HTTPS, chọn **DS** ở góc dưới bên trái rồi chọn **Sign Out**. Lịch HTTP có liên kết **Back to sign in** vì không có phiên để đăng xuất.

WebSecApp bundles local CSS and Newsreader, DM Sans fonts under `app/portal/static/`. Responsive adjustments for narrow viewports live in [portal.css](app/portal/static/portal.css).

## Giới hạn và khôi phục

- Một worker Gunicorn, một phiên cổng sinh viên và một phiên xem lịch mẫu HTTPS. Các quyền này tách biệt trong cùng cookie ký. Chạy kiểm thử, đăng nhập lại, khởi động lại hoặc chuyển chế độ có thể kết thúc phiên cũ. Cookie có thời hạn tối đa 15 phút. Không dùng mô hình này cho hệ thống nhiều người dùng.
- Chỉ Nginx được mở cổng trên `127.0.0.1`. Mạng nội bộ đến Flask dùng HTTP. Khi đo trên Wireshark, xác định đúng chặng trình duyệt đến Nginx. Lab không tự khởi chạy Wireshark hay testssl.sh.
- Khóa demo là chuỗi ngẫu nhiên 192 bit. Flask nhận dấu băm của khóa này. Chỉ Nginx được gắn thư mục TLS ở chế độ đọc. Giữ dự án trong thư mục riêng của tài khoản hệ điều hành và hạn chế quyền truy cập `.runtime/`. Trên Linux/WSL nên dùng hệ thống tệp hỗ trợ quyền POSIX.
- Nếu thiếu khóa, chứng chỉ hết hạn, sai SAN hoặc khóa không khớp, chương trình dừng. Ưu tiên khôi phục bộ gốc. Nếu cần cấp lại, dừng lab, lưu riêng toàn bộ `.runtime/` ở vị trí được bảo vệ ngoài repo rồi chạy lại. Ghi nhận dấu vân tay mới và bắt đầu đợt đo mới.
- Nếu cổng bận hoặc khởi động dở dang, kiểm tra `docker compose -f websecapp/compose.yaml ps` và nhật ký của hai dịch vụ. Không dừng dịch vụ của dự án khác. Không dùng kết quả từ lần khởi động lỗi để kết luận.
