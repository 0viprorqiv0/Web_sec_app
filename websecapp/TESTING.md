# Hướng dẫn kiểm thử WebSecApp · Đề tài 10 SSL/TLS

**Mục tiêu thực hành** là chứng minh ba điều độc lập. Nginx phục vụ đúng chứng chỉ của lab. Người quan sát trên loopback đọc được dữ liệu đăng nhập mẫu qua HTTP và thấy các bản ghi TLS qua HTTPS. Ứng dụng chỉ cấp quyền xem lịch riêng sau khi xác thực thành công qua HTTPS.

[Khởi động lab](README.md) · [Thiết kế sáu giai đoạn](Ke-hoach-SSL-TLS.md) · [Báo cáo](../Docs/websecapp/Report.md)

| Bạn cần làm gì? | Thứ tự thực hiện | Bằng chứng tối thiểu |
|---|---|---|
| Kiểm tra sau khi sửa mã | Mục 1–2 | Kết quả pytest và kiểm thử launcher |
| Chuẩn bị demo trên lớp | Mục 1, 3–6, 8 | Trạng thái cổng, V1–V3, hai luồng đăng nhập mẫu, xác nhận đóng HTTP và các ca thủ công cần chọn |
| Nghiệm thu cả đề tài | Mục 1–9, ghi riêng từng lần đo | Kết quả tự động, quan sát thủ công, hai lần đánh giá và giới hạn |

**Nếu chỉ còn vài phút trước buổi demo**, chạy `sh start-web.sh` từ gốc repo trong Git Bash. Đợi `WebSecApp checks passed. Ready to sign in.` rồi mới mở Wireshark theo mục 5. Nếu lab đã sẵn sàng, dùng `sh start-web.sh status` để tránh tạo lại container giữa buổi.

## 1. Chuẩn bị và giới hạn phép thử

### 1.1. Chọn đúng trang

| Địa chỉ | Dữ liệu được dùng | Kết quả sau khi bấm Sign In |
|---|---|---|
| [HTTP mẫu](http://localhost:1001/demo/login) | `sample01`, mật khẩu mẫu điền sẵn | `200`, xem lịch ngay trong phản hồi POST, không cấp phiên |
| [HTTPS mẫu](https://localhost:1000/demo/login) | Cùng tài khoản mẫu trong cùng lượt chạy | `303` đến `/demo/timetable`, sau đó `200`, có phiên xem lịch mẫu |
| [Cổng sinh viên](https://localhost:1000/login) | `student01`, khóa riêng của tài khoản demo trong `websecapp/.runtime/demo-key.txt` | `303` đến `/timetable`, sau đó `200`, có phiên riêng |

Chỉ thu lưu lượng của **hai trang mẫu**, trong hồ sơ trình duyệt riêng chưa đăng nhập. Tuyệt đối không nhập khóa của `student01` vào HTTP. Dừng thu trước khi chạy kiểm thử tích hợp hoặc thử cổng sinh viên. Không nhập khóa TLS `server.key` vào trình duyệt. Không dùng cổng của dự án Pentest hay mở thêm cổng 1002.

### 1.2. Kiểm tra môi trường

**PowerShell chạy được WebSecApp trực tiếp.** Git Bash hoặc MSYS2 chỉ cần nếu muốn chạy nguyên văn các khối Bash trong tài liệu, gồm launcher `start-web.sh` và bài kiểm thử launcher. Wireshark và trình duyệt không phụ thuộc terminal.

Trong PowerShell, từ thư mục gốc, kiểm tra phiên bản rồi chạy chế độ đối chứng:

```powershell
Set-Location C:\Web_sec_app-pentest
Get-Command openssl,python
openssl version
python websecapp/lab.py compare
if ($LASTEXITCODE -eq 0) { python websecapp/check_lab.py --compare }
```

Nếu lab đã chạy, dùng `python websecapp/lab.py status` để xem trạng thái hoặc `python websecapp/lab.py verify` để xác minh HTTPS mà không dựng lại container.

Nếu dùng **Git Bash hoặc MSYS2 Bash** và muốn chọn cùng OpenSSL CLI 3.6.3 như PowerShell trên máy lab, mở shell con như sau. Nếu terminal đã chọn đúng OpenSSL, bỏ qua bước này.

```sh
cd /c/Web_sec_app-pentest
test -x /c/msys64/mingw64/bin/openssl.exe &&
  env -u PROMPT_COMMAND PS1='websecapp:\w\$ ' \
    PATH="/c/msys64/mingw64/bin:$PATH" bash --noprofile --norc -i
```

Chạy các khối Bash còn lại trong shell con. Prompt đơn giản tránh gọi `__git_ps1` khi bỏ qua profile. Dùng `exit` để quay lại terminal cha với PATH ban đầu. Cấu hình này không cần sửa profile, `~/bin` hoặc PATH hệ thống.

```sh
command -v openssl
openssl version
python3 -c "import shutil, ssl, subprocess, sys; print(sys.executable, sys.version, ssl.OPENSSL_VERSION, shutil.which('openssl'), flush=True); subprocess.run(['openssl', 'version'], check=True)"
docker version
docker compose version
sh start-web.sh --help
```

Cần Python từ 3.11 có SSL, OpenSSL hỗ trợ các tùy chọn trong [check_lab.py](check_lab.py), Docker Desktop chạy Linux containers và Compose có `up --wait`. Launcher ưu tiên `python3`, rồi đến `python` nếu cần. Nếu launcher dùng `python`, chạy lại lệnh chẩn đoán bằng `python`. Ghi riêng đường dẫn và phiên bản CLI (cả khi gọi qua Python) và `ssl.OPENSSL_VERSION` (thư viện được Python nạp). Trên máy lab, Python 3.11 cài riêng nạp thư viện 3.0.13 nhưng vẫn gọi CLI 3.6.3. Trong PowerShell, dùng `Get-Command openssl,python` để xem đường dẫn và chạy cùng lệnh chẩn đoán bằng `python`. Nếu Docker chưa có phần **Server**, xử lý Docker trước mục 3. Mục 2 vẫn chạy được khi đã có thư viện kiểm thử.

### 1.3. Tạo thư mục cho một lượt đo

```sh
umask 077
run="local-evidence/websecapp/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p local-evidence/websecapp && mkdir "$run" &&
  mkdir "$run"/{verification,traffic,before,changes,after,redacted}
printf '%s\n' "$run"
git check-ignore "$run/traffic/compare.pcapng"
```

Nếu tạo thư mục lỗi hoặc Git không in đường dẫn được bỏ qua, dừng lưu bằng chứng và kiểm tra lại. Mỗi lần đo mới dùng thư mục mới. Trên Windows kiểm tra quyền đọc của thư mục bằng **Properties → Security**. Ghi mã lượt, người thực hiện, thời gian UTC, phiên bản công cụ, trình duyệt và chế độ chạy vào biên bản ở mục 9. Không sao chép thư mục `.runtime/` vào hồ sơ.

## 2. Kiểm thử ngoại tuyến trước khi dựng lab

Dùng môi trường Python riêng đã kích hoạt. Nếu chưa có, có thể tạo bằng `python -m venv websecapp/.venv/qa` rồi chạy `source websecapp/.venv/qa/Scripts/activate` với Python Windows hoặc `source websecapp/.venv/qa/bin/activate` với Python POSIX. Chỉ cài thư viện ở lần đầu hoặc khi danh sách phụ thuộc thay đổi.

```sh
python -m pip install -r websecapp/requirements-test.txt
python -m pytest -q websecapp/tests --tb=short
sh -n start-web.sh
sh tests/test_quick_start.sh
```

Đọc kết quả sau **từng lệnh**. Kiểm tra mã thoát ngay bằng `echo $?` nếu cần. Pytest phải thu thập được ca thử và không có lỗi. `sh -n` thành công thường không in gì. Dòng cuối của bài kiểm thử launcher phải là `Quick-start checks passed.` Nếu đã có Ruff, chạy thêm `ruff check websecapp` và `ruff format --check websecapp`.

[test_quick_start.sh](../tests/test_quick_start.sh) dùng tiến trình giả và tự gọi launcher nhiều lần. Bài này kiểm tra thứ tự khởi động, truyền mã lỗi và việc không in thông báo sẵn sàng khi bước kiểm thử thất bại. Chạy riêng bài này. Không gọi ngược nó từ `start-web.sh`.

### 2.1. Ma trận ca thử

Các mã dưới đây theo tài liệu này. Khi đối chiếu với kế hoạch tổng thể, ghi cả mã và tên tình huống vì một số mã APP và CFG có cách nhóm khác nhau. [test_portal.py](tests/test_portal.py) dùng Flask test client. [test_configuration.py](tests/test_configuration.py) dùng tệp tạm và mô phỏng tiến trình. Một số hành vi được kiểm tra lại qua Nginx ở mục 3.

| Mã | Cách thử | Điều kiện đạt |
|---|---|---|
| APP-01 | Mở lịch khi chưa đăng nhập. Đăng nhập đúng, tải lại lịch, đăng xuất và gửi lại cookie cũ | Trước và sau phiên được chuyển về đăng nhập. Trong phiên thấy môn Web Security |
| APP-02 | Sai khóa, thiếu CSRF, token sai, token Unicode hoặc token trước đăng nhập | Sai khóa trả 401. CSRF sai trả 403. Không có phiên mới hoặc lỗi 500 |
| APP-03 | Gọi GET /logout, POST có CSRF cũ rồi POST đúng | Lần lượt 405, 403, 303. Kiểm thử tích hợp còn kiểm tra POST thiếu CSRF |
| APP-04 | Đăng nhập lần thứ hai bằng trình duyệt khác | Chỉ phiên mới xem được thời khóa biểu |
| APP-05 | Xem cookie và header, thử giá trị chứa thẻ HTML | Secure, HttpOnly, SameSite=Strict, no-store, CSP. Không phản chiếu dữ liệu nhập sai |
| SESSION-02 | Tạo cookie phiên đã ký nhưng quá thời hạn 15 phút | Yêu cầu mới không mở lịch và chuyển về `/login` |
| LOG-01 | Ghi nhận đăng nhập sai và đúng trong log kiểm thử | Chỉ có mã sự kiện; không có khóa, mật khẩu hoặc CSRF |
| CMP-01 | Bấm Sign In trên hai trang `/demo/login` | HTTP trả lịch mẫu 200, không cấp cookie. HTTPS chuyển hướng 303, tải lại lịch được, đăng xuất sẽ thu hồi phiên mẫu |
| CMP-02 | Đổi dữ liệu mẫu, lặp trường, thêm trường hoặc gửi quá 4 KiB | Trả 400 hoặc 413. HTTPS thiếu CSRF trả 403. Không cấp quyền vào `/timetable` |
| CFG-01 | Thư mục tạm chỉ có khóa, dữ liệu mẫu sai dấu băm, SAN thừa IP | Từ chối khởi động và giữ nguyên tệp gốc |
| CFG-02 | Đọc Compose và mô phỏng lỗi tiến trình | Chỉ hai service. Flask không công bố cổng. Cổng HTTP cần cấu hình bổ sung. Lỗi được báo về |
| CFG-03 | Mô phỏng dùng lại bộ hợp lệ, đối chiếu chứng chỉ thật ở mục 4 và 8 | Không phát hành lại chứng chỉ. Dấu vân tay ổn định |
| TLS-01/03 | Đặt thời điểm xác minh trước `notBefore` và sau `notAfter` | OpenSSL trả lỗi xác minh trong cả hai trường hợp |
| TLS-02 | Ghép private key với certificate khác trong bundle tạm | Chuẩn bị bundle thất bại; tệp certificate gốc không bị thay thế |
| TLS-04 | Làm cho certificate Nginx phục vụ khác certificate cục bộ | Kiểm tra nhận dạng thất bại với lỗi fingerprint/certificate mismatch |
| TLS-05 | Xác minh certificate tự ký không có trust store rồi thêm `-trusted` | Không trust khi thiếu CA; thành công khi nạp đúng certificate |
| INFRA-01 | Mô phỏng phản hồi readiness không hợp lệ | Kiểm tra dừng với lỗi dịch vụ, không báo sẵn sàng |
| INFRA-02 | Mô phỏng lỗi `docker compose` | Lỗi được truyền ra caller; không che giấu bằng trạng thái thành công |
| INFRA-03 | Dựng lại bundle đã có và đối chiếu fingerprint | Không phát hành lại certificate; fingerprint DER giữ nguyên |

### 2.2. Khoanh vùng lỗi theo lớp kiểm tra

Chạy riêng nhóm liên quan với `-v` để biết chính xác dữ liệu nào bị từ chối. Các ca dưới đây dùng dữ liệu tổng hợp trong bộ nhớ.

```sh
python -m pytest -v websecapp/tests/test_portal.py -k 'invalid_demo_form or reject_oversize'
python -m pytest -v websecapp/tests/test_portal.py -k 'session or logout or second_login or invalid_token'
python -m pytest -v websecapp/tests/test_configuration.py
```

| Hiện tượng | Lớp cần xem | Diễn giải |
|---|---|---|
| Không sửa được ô mẫu | [HTML](app/portal/templates/demo_login.html) | Ô mật khẩu hiển thị bị khóa. Một trường ẩn gửi mật khẩu mẫu. Cần xem thêm kết quả xác thực ở máy chủ |
| `400` khi sai mẫu, thừa hoặc lặp trường | [Flask](app/portal/routes.py) | Biểu mẫu mẫu yêu cầu đúng tên, giá trị và số lần xuất hiện của từng trường. Với HTTPS, ca thử dùng CSRF hợp lệ để tách nguyên nhân |
| `401` ở cổng sinh viên hoặc `403` khi CSRF sai | Flask | Phân biệt sai thông tin đăng nhập với yêu cầu bị từ chối trước bước xác thực |
| `413` khi thân yêu cầu vượt 4096 byte | [Nginx](nginx/portal.conf) và [Flask](app/portal/__init__.py) | Pytest chỉ xác nhận giới hạn Flask với mẫu quá cỡ. Mã 413 qua proxy chưa đủ xác định lớp nào trả lỗi |
| Host lạ trả `400` trong pytest và `421` qua HTTPS | Flask và Nginx | Hai điểm kiểm tra khác nhau. Đối chiếu đúng kỳ vọng của từng lớp |

## 3. Dựng lab và kiểm thử tích hợp

Tắt Wireshark và kết thúc phiên trình diễn trước khi chạy. Lệnh đầu tạo lại hai container và tự gọi `check_lab.py --compare`. Mỗi lần kiểm thử có thể thay thế phiên trình duyệt đang dùng.

```sh
sh start-web.sh compare
sh start-web.sh status
docker compose -f websecapp/compose.yaml exec -T nginx nginx -t
```

Chỉ tiếp tục sau khi lệnh đầu trả mã 0 và in `WebSecApp checks passed. Ready to sign in.`. Xác nhận hai dịch vụ `nginx`, `portal` đều healthy. Cổng Nginx phải là `127.0.0.1:1000->443/tcp` và `127.0.0.1:1001->80/tcp`. Flask không có ánh xạ từ host. Nếu thấy `0.0.0.0`, `[::]` hoặc cổng lạ được công bố cho lab, dừng trình diễn và kiểm tra Compose.

### 3.1. Đọc kết quả tự động

| Mã | Điều kiện | Kỳ vọng |
|---|---|---|
| NET-01 | Hai dịch vụ healthy | Mặc định chỉ 127.0.0.1:1000. Đối chứng có thêm 127.0.0.1:1001. Flask không có ánh xạ cổng host |
| NET-02 | HTTP truy cập trang riêng với header giao thức do máy khách đặt | Nginx trả 404. HTTPS có Host không hợp lệ trả 421. Đường kiểm tra sẵn sàng nội bộ không công khai |
| V1 | OpenSSL không nạp chứng chỉ tin cậy | Thất bại vì chứng chỉ tự ký. Lỗi kết nối không được tính là đạt |
| V2 | Nạp bản công khai tại máy khách, kiểm tra tên localhost và từng phiên bản | TLS 1.2 và 1.3 đều thành công. Ghi bộ mã từng phiên |
| V3 | Giữ SNI localhost và bản tin cậy, xác minh danh tính IP 127.0.0.1 | Bị từ chối vì SAN thiếu IP |
| E2E | Nhận biểu mẫu, gửi CSRF và khóa giả lập, đọc lịch, đăng xuất, kiểm tra lại | Đúng mã phản hồi, cookie và luồng chuyển trang. Cookie đã thu hồi không mở được lịch |

Khi thất bại, ghi mã ca, thời điểm UTC, phiên bản công cụ, chế độ, mã thoát và thông báo đã lược dữ liệu nhạy cảm. Dừng đối chiếu nếu sai chứng chỉ, sai cổng, thiếu phản hồi hoặc dịch vụ không healthy.

### 3.2. Những gì bộ tự động đã chứng minh

Bộ offline hiện có các ca âm tính cho certificate chưa hiệu lực/hết hạn, private key không khớp, trust store, fingerprint bị thay đổi, cookie phiên hết hạn, cookie bị thu hồi, session thay thế, CSRF, log và các ranh giới container. Các ca này kiểm tra bằng fixture hoặc mock có điều kiện thất bại rõ ràng; chúng không thay thế quan sát trình duyệt, bắt gói, đánh giá `testssl.sh` hoặc khởi động lại container thật.

| Nhóm còn thiếu bằng chứng thực tế | Cách hoàn tất | Không đánh dấu đạt khi |
|---|---|---|
| HTTP-01, TLS handshake, HTTP/TLS traffic | Wireshark trên Npcap Loopback Adapter theo mục 5 | Không có đúng adapter, sai cổng hoặc không ghép được stream với thao tác |
| TLS-configuration | Chạy `testssl.sh` chỉ với `https://localhost:1000/`, lưu phiên bản và output đã lược | Công cụ không chạy, scope khác lab hoặc output không có thời điểm |
| Browser security behavior | Thử Chrome/Firefox profile riêng: trust warning, Back, reload, HTTP upgrade | Chỉ có Flask test client hoặc ảnh chụp không có Network evidence |
| INFRA-01/02/03 thực tế | Dùng bản sao lab: dừng portal, chiếm 1000, rồi restart container | Thao tác trên dịch vụ khác hoặc không lưu log Compose trước/sau |
| Evidence integrity | Tạo `manifest.sha256` cho các tệp bằng chứng sau khi che dữ liệu, rồi kiểm tra lại | Hash tạo sau khi chỉnh tệp hoặc bao gồm khóa, cookie, token |

### 3.3. Khi launcher dừng giữa chừng

1. Chạy `sh start-web.sh status`. Nếu container thiếu hoặc chưa healthy, xem `docker compose -f websecapp/compose.yaml logs --tail 40 nginx portal` tại máy. Không đưa nhật ký thô vào báo cáo.
2. Nếu Docker báo cổng bận, dùng PowerShell `Get-NetTCPConnection -LocalPort 1000,1001 -State Listen` để xem PID. Xác định ứng dụng sở hữu trước khi xử lý. Không dừng dịch vụ khác để lấy cổng.
3. Nếu hai dịch vụ đã healthy, chạy `sh start-web.sh verify` để tách lỗi chứng chỉ hoặc biểu mẫu khỏi lỗi phiên. Sau khi xử lý, chạy `sh start-web.sh check --compare` để kiểm tra lại hai cổng mà không dựng lại.
4. Nếu cần chẩn đoán riêng bước dựng, chạy `python websecapp/lab.py compare` rồi `python websecapp/check_lab.py --compare`. Lệnh Python đầu chỉ kiểm tra mức sẵn sàng. Khi không có đối số, `lab.py` chỉ bật HTTPS còn `start-web.sh` bật cả hai cổng.

## 4. Xác minh chứng chỉ và giao thức bằng OpenSSL

### 4.1. Đúng chứng chỉ nào đang được phục vụ?

```sh
cert=websecapp/.runtime/tls/server.crt
openssl x509 -in "$cert" -noout -subject -issuer -dates -ext subjectAltName -fingerprint -sha256
sh start-web.sh verify
```

1. Đối chiếu thời gian hiện tại với `notBefore` và `notAfter`. SAN của lab chỉ có `DNS:localhost`. Dùng tên `localhost` khi mở HTTPS.
2. So sánh SHA-256 do OpenSSL in với dòng `Server SHA-256`. Bỏ dấu phân cách và quy về cùng chữ hoa hoặc thường. Đối chiếu đủ 64 ký tự hex. Không lấy SHA-256 của tệp văn bản PEM để so với dấu vân tay của chứng chỉ DER.
3. Lưu hai kết quả vào `verification/`. Nếu lệch, dừng đăng nhập. Kiểm tra cổng, dịch vụ và tệp được gắn vào Nginx. Không bỏ xác minh TLS để tiếp tục.

### 4.2. Tách ba câu hỏi V1–V3

Launcher đã chạy các ca này. Dùng các lệnh sau để trình bày riêng từng kết quả. Chạy trong cùng cửa sổ Git Bash với mục 4.1. Địa chỉ TCP và tên SNI cố định. Thay đổi duy nhất giữa các nhóm là nguồn tin cậy, phiên bản yêu cầu hoặc danh tính cần xác minh.

```sh
tls_client() {
  openssl s_client -connect 127.0.0.1:1000 -servername localhost \
    -verify_return_error -brief -no-CApath -no-CAstore "$@" </dev/null
}

# V1
tls_client -no-CAfile -verify_hostname localhost
echo "$?"

# V2
tls_client -CAfile "$cert" -verify_hostname localhost -tls1_2
echo "$?"
tls_client -CAfile "$cert" -verify_hostname localhost -tls1_3
echo "$?"

# V3
tls_client -CAfile "$cert" -verify_ip 127.0.0.1
echo "$?"
```

| Ca | Kỳ vọng để đánh dấu đạt | Ghi vào biên bản |
|---|---|---|
| V1 | Mã khác 0 và lỗi `self-signed certificate` | Máy khách chưa tin chứng chỉ tự ký |
| V2a, V2b | Cả hai trả 0, xác minh thành công và đúng phiên bản yêu cầu | Mỗi phiên ghi riêng `Protocol version` và `Ciphersuite` |
| V3 | Mã khác 0 và lỗi `IP address mismatch` | Chứng chỉ được tin nhưng SAN không chứa địa chỉ IP |

`Connection refused`, timeout hoặc tùy chọn OpenSSL không được hỗ trợ đều là **chưa đủ căn cứ** cho V1 và V3. Hai phiên V2 chỉ cho biết các bộ mã đã chọn. Đọc thêm về [cách s_client xử lý lỗi xác minh](https://docs.openssl.org/3.6/man1/openssl-s_client/).

## 5. OBS-01 · Quan sát đăng nhập bằng Wireshark

**Điểm quan sát** là trình duyệt ↔ Nginx trên máy chạy Docker. Nginx kết thúc TLS rồi chuyển tiếp HTTP tới Flask qua mạng Docker. Nếu thu ở cổng nội bộ 8000, cả hai luồng đều có thể hiện dữ liệu rõ và kết quả không trả lời câu hỏi của bài này.

### 5.1. Chuẩn bị trước khi bấm Sign In

1. Xác nhận mục 3 và 4 đã đạt. Dùng hồ sơ trình duyệt riêng cho lab, không dùng dữ liệu tự điền cá nhân. Đối chiếu chứng chỉ trong trình duyệt với dấu vân tay đã ghi. Nếu hồ sơ chưa tin chứng chỉ và không hỗ trợ tin cậy riêng cho lab, ghi nhận cảnh báo. Không tắt kiểm tra TLS. Báo cáo riêng kết quả V2 và phần trình duyệt chưa thực hiện được.
2. Đóng hoàn toàn phiên trình duyệt lab trước đó để lần mở sau tạo kết nối mới. Mở Wireshark trên Windows, chọn **Npcap Loopback Adapter** hoặc **Adapter for loopback traffic capture**. Nếu không thấy, chạy `Get-Service npcap` bằng PowerShell và kiểm tra cài đặt Npcap. Không chuyển sang thu toàn bộ Wi-Fi.
3. Trong **Capture Options**, đặt **Capture Filter** bên dưới. Dùng hồ sơ Wireshark không nạp khóa phiên TLS. Bắt đầu thu **trước khi mở hai URL**.

```text
host 127.0.0.1 and (tcp port 1000 or tcp port 1001)
```

4. Trong trình duyệt, mở **DevTools → Network**, bật **Preserve log** để giữ cả bước chuyển hướng. Mở [HTTP mẫu](http://localhost:1001/demo/login), xác nhận thanh địa chỉ vẫn là HTTP. Ghi thời điểm, bấm **Sign In** một lần. Ghi trạng thái POST và dòng **No session created**.
5. Mở [HTTPS mẫu](https://localhost:1000/demo/login). Đối chiếu hai giá trị ở **Public sample account** với trang trước trong cùng lượt chạy. Bấm **Sign In** một lần. Ghi thời điểm, POST `303`, GET `200` và dòng **Demo session active**. Nếu cần, chọn từng yêu cầu trong Network để xem **Status Code** và **Location**.
6. Dừng thu ngay. Chọn **File → Save As** và lưu `traffic/compare.pcapng` trong thư mục của lượt đo. Không chia sẻ tệp gốc. Không xuất HAR chứa cookie hay nội dung form.

### 5.2. Đọc đúng gói tin

Nhập **từng dòng** vào ô **Display Filter** của Wireshark sau khi thu. Ghi số khung ở cột **No.**, cổng nguồn, cổng đích, thời gian và `tcp.stream` trong phần TCP. Khi muốn xem hai chiều của một kết nối, chọn gói rồi **Follow → TCP Stream**. Có thể thay `N` trong `tcp.stream == N` bằng chỉ số thực tế của kết nối đó.

| Mục đích | Display Filter | Kiểm tra gì? |
|---|---|---|
| Tìm cả hai chiều HTTP | `tcp.port == 1001` | Có lưu lượng đến và đi từ cổng 1001 |
| Tìm yêu cầu đăng nhập | `tcp.dstport == 1001 && http.request.method == "POST" && http.request.uri == "/demo/login"` | Mở phần form URL-encoded hoặc luồng TCP. Đọc `student_id=sample01` và trường `password` trong thân POST gửi tới Nginx |
| Tìm phản hồi HTTP | `tcp.srcport == 1001 && http.response.code == 200` | Ghép với POST theo stream và thứ tự yêu cầu. Phản hồi GET ban đầu cũng có thể trả 200 |
| Xem toàn bộ lưu lượng HTTPS | `tcp.port == 1000` | Có hai chiều tại thời điểm đăng nhập |
| Tìm ClientHello | `tcp.dstport == 1000 && tls.handshake.type == 1` | Ghi khung tin và các phiên bản máy khách đề nghị |
| Tìm ServerHello | `tcp.srcport == 1000 && tls.handshake.type == 2` | Xem phiên bản được chọn và cipher suite. Với TLS 1.3, xem thêm `supported_versions` |
| Quan sát bản ghi TLS | `tcp.port == 1000 && tls.record.content_type == 23` | Ghép thời điểm và chiều truyền với Network. Không suy ra từng bản ghi tương ứng một POST |

**Bằng chứng HTTP** phải là thân yêu cầu gửi đi. Trang HTML trả về đã chứa dữ liệu mẫu nên việc tìm thấy `sample01` trong phản hồi không chứng minh trình duyệt đã gửi biểu mẫu. Nếu nội dung chia nhiều gói, đọc luồng đã ghép và chỉ rõ phần nằm sau dòng `POST /demo/login`.

**Bằng chứng HTTPS** cần cả luồng TLS hai chiều lẫn kết quả thao tác ở trình duyệt. DevTools nhìn được dữ liệu tại đầu cuối. Wireshark không nạp khóa phiên thì không đọc trực tiếp được biểu mẫu trong các bản ghi đã mã hóa. Với [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-5.2), kiểu ngoài 23 cũng có thể chứa thông điệp bắt tay đã mã hóa. Dùng OpenSSL mục 4 để kiểm tra chứng chỉ khi Wireshark không hiện Certificate.

### 5.3. Khi bộ lọc không ra kết quả

| Hiện tượng | Cách kiểm tra tiếp | Quyết định |
|---|---|---|
| Không có gói nào | Xóa Display Filter, xem tổng số gói đã thu, kiểm tra adapter, cổng và URL | Nếu Capture Filter đã loại gói cần thiết, phải thu lại |
| Chỉ thấy TCP | **Analyze → Decode As** rồi gán TCP 1001 cho HTTP và 1000 cho TLS | Lọc lại trên tệp đã lưu trước khi quyết định thu lại |
| Không có HTTP POST | Kiểm tra trình duyệt có tự nâng cấp thành `https://localhost:1001` hay chưa, xem Network có POST thật không | Nếu trình duyệt ngăn HTTP, ghi hạn chế và dùng kiểm thử tích hợp riêng. Chưa đạt bằng chứng Wireshark |
| Có TLS nhưng thiếu Hello | Có thể đã thu muộn hoặc trình duyệt dùng lại kết nối | Bắt đầu thu trước một phiên trình duyệt mới |
| Tìm thấy trường mẫu ở cả hai bên | Kiểm tra đúng cổng, hướng, luồng, điểm thu và cấu hình giải mã | Không kết luận trước khi loại trừ thu sai chặng hoặc nạp khóa phiên |
| Nhiều kết nối cùng lúc | Đối chiếu thời điểm bấm, cổng tạm của máy khách và chỉ số stream | Nếu không ghép được, thu riêng từng thao tác và giữ cả hai tệp |

Tham khảo Wireshark về [Capture Filter](https://www.wireshark.org/docs/wsug_html_chunked/ChCapCaptureFilterSection.html), [trường HTTP](https://www.wireshark.org/docs/dfref/h/http.html) và [trường TLS](https://www.wireshark.org/docs/dfref/t/tls.html).

### 5.4. Hình cần đưa vào báo cáo

- **Hình A** — HTTP, chiều trình duyệt → Nginx, cổng 1001, số khung, đường dẫn POST và tên các trường mẫu.
- **Hình B** — HTTPS, cổng 1000, số khung ClientHello và ServerHello, phiên bản và bộ mã được chọn.
- **Hình C** — Hai chiều TLS tại thời điểm bấm Sign In, kèm ảnh Network đã cắt chỉ còn tên yêu cầu, thời gian và mã phản hồi.
- Lưu bản đã che giá trị mật khẩu, cookie và CSRF vào `redacted/`. Ghi mã lượt và vị trí thu trong chú thích. Việc HTTP không tạo phiên và HTTPS có phiên là quyết định của ứng dụng. Thuộc tính bảo mật đường truyền được quan sát riêng trong các gói tin.

## 6. Kiểm thử thủ công trước khi bảo vệ

| Mã | Thao tác | Tiêu chí |
|---|---|---|
| UI-01 | Mở đăng nhập, lịch và đối chứng ở 360 px và 1280 px. Dùng Tab và Enter | Nhãn, focus và nút dễ thấy. Bảng lịch không đẩy toàn trang tràn ngang |
| UI-02 | Đăng xuất rồi thử nút Back, tải lại và mở trực tiếp `/timetable` | Không còn thấy lịch riêng. Yêu cầu mới tới `/timetable` chuyển về `/login` |
| UI-03 | Đăng nhập lại và để phiên không phát sinh yêu cầu trong hơn 15 phút | Yêu cầu mới tới `/timetable` chuyển về `/login`. Đăng nhập lại bằng khóa demo hợp lệ vẫn mở được lịch |
| TLS-04 | Trong bản sao lab riêng, dùng cặp khóa không khớp, chứng chỉ hết hạn hoặc cổng đang bận | Trả lỗi và không thông báo sẵn sàng. Không chỉnh bộ khóa đang sử dụng |
| OBS-01 | So sánh hai yêu cầu đăng nhập giả lập giữa trình duyệt và Nginx | Kiểm tra đúng chiều POST và thời điểm phản hồi. Ghi số khung tin. Kiểm tra việc tự nâng cấp HTTP của trình duyệt |
| REP-01 | Đối chiếu báo cáo cấu hình cục bộ trong cùng điều kiện trước/sau | Phân biệt cảnh báo tin cậy, chính sách giao thức và lỗi công cụ. Phần thiếu bằng chứng ghi chưa đủ căn cứ |

**UI-02:** Trong DevTools → Network, bật **Preserve log**. Kiểm tra ngay màn hình sau khi bấm Back, rồi mới tải lại. Ghi riêng nếu trình duyệt khôi phục ảnh trang lịch mà không gửi yêu cầu, kể cả khi tải lại chuyển về đăng nhập đúng. Kiểm tra `Cache-Control: no-store` trên phản hồi lịch trong phiên.

**UI-03:** Dùng hồ sơ trình duyệt riêng và không đăng nhập ở hồ sơ thứ hai trong thời gian chờ. Ghi thời điểm phản hồi đăng nhập, đóng tab lịch nếu cần để tránh yêu cầu nền, rồi mở trực tiếp `https://localhost:1000/timetable` trong cùng hồ sơ sau hơn 15 phút. Ghi thời gian chờ thực tế và mã `302`/đích `/login` trước khi đăng nhập lại. Nếu không giữ được một phiên độc lập trong thời gian chờ, ghi **chưa đủ căn cứ** và thử lại.

### 6.1. Chuẩn bị một lượt kiểm thử thủ công

Các khối Bash bên dưới chạy từ gốc repository trong Git Bash hoặc MSYS2 Bash (xem mục 1.2). Dùng một hồ sơ trình duyệt mới và không dùng dữ liệu cá nhân. Các ca dưới đây có thể làm thay đổi trạng thái Docker; chạy `sh start-web.sh compare` trước khi bắt đầu và chạy `sh start-web.sh start` ở cuối nếu muốn đóng HTTP.

```sh
cd /c/Web_sec_app-pentest
sh start-web.sh compare
cert=websecapp/.runtime/tls/server.crt
run="local-evidence/websecapp/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run"/{verification,traffic,before,changes,after,redacted}
```

Ghi mã lượt, UTC, trình duyệt, phiên bản OpenSSL, phiên bản Docker và trạng thái ban đầu vào `verification/run-info.txt`. Không chép `.runtime/` vào thư mục bằng chứng.

### 6.2. TLS-01 đến TLS-06 · kiểm tra bằng chứng chỉ tạm

Các ca này không sửa certificate đang được Nginx dùng.

**TLS-01 và TLS-03 — hết hạn/chưa đến ngày hiệu lực.** Dùng chính certificate thật nhưng dịch thời điểm kiểm tra bằng `-attime`; như vậy không cần đổi đồng hồ máy:

```sh
python3 - "$cert" <<'PY' | tee "$run/verification/tls-validity.txt"
import ssl
import subprocess
import sys

cert = sys.argv[1]
dates = subprocess.check_output(
    ["openssl", "x509", "-in", cert, "-noout", "-startdate", "-enddate"],
    text=True,
).splitlines()
not_before = ssl.cert_time_to_seconds(dates[0].split("=", 1)[1])
not_after = ssl.cert_time_to_seconds(dates[1].split("=", 1)[1])
for label, timestamp in (("TLS-03", not_before - 1), ("TLS-01", not_after + 1)):
    result = subprocess.run(
        [
            "openssl", "verify", "-check_ss_sig", "-purpose", "sslserver",
            "-verify_hostname", "localhost", "-trusted", cert,
            "-attime", str(timestamp), cert,
        ],
        capture_output=True,
        text=True,
    )
    print(label, "exit=", result.returncode, (result.stdout + result.stderr).strip())
    if result.returncode == 0:
        raise SystemExit(f"{label} unexpectedly accepted")
PY
```

Kết quả đạt là cả hai mã thoát khác `0`, với lý do `not yet valid` và `expired`. Đây là kiểm tra xác minh của máy khách; Nginx có thể vẫn khởi động khi certificate hết hạn, nhưng trình duyệt/OpenSSL phải từ chối xác minh.

**TLS-02 — private key không khớp.** Tạo key khác trong thư mục tạm rồi dùng Python kiểm tra cặp tệp; không thay `websecapp/.runtime/tls/server.key`:

```sh
tmp=$(mktemp -d)
openssl genrsa -out "$tmp/wrong.key" 2048 2>/dev/null
openssl x509 -in "$cert" -noout -modulus | openssl sha256
openssl rsa -in "$tmp/wrong.key" -noout -modulus | openssl sha256
python3 - "$cert" "$tmp/wrong.key" <<'PY'
import ssl
import sys

try:
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(sys.argv[1], sys.argv[2])
except ssl.SSLError as exc:
    print("TLS-02 PASS:", exc)
else:
    raise SystemExit("TLS-02 FAIL: mismatched key was accepted")
PY
rm -rf "$tmp"
```

Hai digest modulus phải khác nhau và `load_cert_chain` phải thất bại. Nếu muốn kiểm tra lỗi khởi động Nginx thật, làm trên bản sao lab/worktree riêng; không đổi bundle đang dùng cho các ca còn lại.

**TLS-04 — certificate bị thay đổi.** Chạy `sh start-web.sh verify`, lưu dòng `Server SHA-256`, rồi so với fingerprint của certificate:

```sh
openssl x509 -in "$cert" -noout -fingerprint -sha256 \
  | tee "$run/verification/cert-fingerprint.txt"
sh start-web.sh verify | tee "$run/verification/served-fingerprint.txt"
```

Bỏ dấu `:` rồi so sánh đúng 64 ký tự hex. Nếu cố ý sửa một bản sao PEM, fingerprint của bản sao phải khác và kiểm tra nhận dạng phải thất bại; không sửa tệp trong `.runtime`.

**TLS-05 — máy khách chưa tin certificate.**

```sh
openssl s_client -connect 127.0.0.1:1000 -servername localhost \
  -verify_return_error -brief -no-CApath -no-CAstore \
  -no-CAfile -verify_hostname localhost </dev/null
echo "V1 exit=$?"
openssl s_client -connect 127.0.0.1:1000 -servername localhost \
  -verify_return_error -brief -no-CApath -no-CAstore \
  -CAfile "$cert" -verify_hostname localhost </dev/null
echo "trusted exit=$?"
```

V1 phải khác `0`; lần có `-CAfile` phải bằng `0`. Với trình duyệt, dùng profile riêng và ghi cảnh báo certificate; không tắt kiểm tra TLS toàn hệ thống.

**TLS-06 — khởi động lại container.** Ghi fingerprint trước, restart rồi kiểm tra lại:

```sh
before=$(openssl x509 -in "$cert" -outform DER | sha256sum)
docker compose -f websecapp/compose.yaml restart nginx portal
docker compose -f websecapp/compose.yaml up -d --wait --wait-timeout 90
sh start-web.sh verify | tee "$run/verification/restart-verify.txt"
after=$(openssl x509 -in "$cert" -outform DER | sha256sum)
printf '%s\n%s\n' "$before" "$after" | tee "$run/verification/restart-fingerprint.txt"
test "$before" = "$after"
```

Sau restart, cả hai service phải healthy, `verify` phải thành công và digest DER phải giữ nguyên. Nếu test `start` ở cuối, ghi rõ đó là recreate chứ không chỉ restart.

### 6.3. HTTP-01, HTTP-02 và quan sát trình duyệt

1. Mở Wireshark trên **Npcap Loopback Adapter**. Capture filter là `host 127.0.0.1 and (tcp port 1000 or tcp port 1001)`. Bắt đầu thu trước khi mở URL.
2. Mở `http://localhost:1001/demo/login`. Ghi address bar, request POST, response và dòng `No session created`. Nếu trình duyệt tự đổi URL sang HTTPS, lưu hiện tượng đó là HTTP-01 **đã quan sát: auto-upgrade**; không tự gọi đó là server redirect.
3. Mở `https://localhost:1000/demo/login`, ghi cảnh báo trust nếu có, rồi mở DevTools → Network → **Preserve log**. Bấm Sign In một lần và ghi POST `303`, GET `200`, `Demo session active`.
4. Dừng capture và lưu `traffic/compare.pcapng`. Trong Wireshark lọc lần lượt `tcp.port == 1001`, `tcp.dstport == 1001 && http.request.method == "POST"`, `tcp.dstport == 1000 && tls.handshake.type == 1`, `tcp.srcport == 1000 && tls.handshake.type == 2` và `tcp.port == 1000 && tls.record.content_type == 23`. Ghi số frame và `tcp.stream`; không xuất HAR chứa cookie.
5. Với HTTP-02, trong tab mới mở `http://localhost:1001/login` và `http://localhost:1001/timetable`. Cả hai phải bị từ chối, thường là `404`; chỉ `/demo/login`, `/compare` và tài nguyên tĩnh được phép ở cổng đối chứng. Ghi status từ Network.

Nếu không thấy POST, Hello hoặc đúng cổng, kết luận là **chưa đủ căn cứ**, thu lại với profile mới; không dùng gói ở mạng Docker nội bộ để thay cho chặng trình duyệt ↔ Nginx.

### 6.4. SESSION-01 đến SESSION-03 · phiên trên trình duyệt

- **SESSION-01:** Đăng nhập HTTPS, ghi request GET `/timetable`, bấm Sign Out, rồi dùng Back và Reload. Mở trực tiếp `/timetable` sau đó. Yêu cầu mới phải chuyển về `/login`; cookie cũ không mở lại lịch.
- **SESSION-02:** Đăng nhập một lần, ghi thời điểm, không đóng/mở lại ứng dụng để tránh nhầm cookie mới. Chờ ít nhất 16 phút rồi mở trực tiếp `/timetable`. Kỳ vọng là `302` đến `/login`; ghi thời gian chờ thực tế và ảnh Network. Ca tự động đã kiểm tra cookie quá hạn bằng timestamp giả lập, nhưng không thay cho lần chờ thật này.
- **SESSION-03:** Dùng hai profile trình duyệt riêng. Đăng nhập profile A, xác nhận xem được lịch; đăng nhập profile B bằng cùng khóa; quay lại A và tải `/timetable`. Với chính sách một phiên của lab, A phải bị chuyển về `/login`, B vẫn xem được lịch.

### 6.5. INFRA-01 đến INFRA-03, resource và log

**INFRA-01 — Flask dừng:**

```sh
docker compose -f websecapp/compose.yaml stop portal
curl --cacert "$cert" -i --max-time 10 https://localhost:1000/login
docker compose -f websecapp/compose.yaml up -d portal
docker compose -f websecapp/compose.yaml up -d --wait --wait-timeout 90
sh start-web.sh check
```

Trong lúc portal dừng, Nginx phải trả lỗi upstream (`502`/`504` tùy thời điểm), không trả lịch hoặc trang thành công. Sau khi dựng lại, `check` phải phục hồi. Lưu status và log đã lược, không lưu credential.

**INFRA-02 — cổng bị chiếm:** dừng lab trước, tạo listener tạm trên loopback, rồi chạy launcher. Lệnh này chỉ giữ cổng trong 120 giây:

```sh
sh start-web.sh stop
python3 -c 'import socket,time; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",1000)); s.listen(); time.sleep(120)' &
holder=$!
set +e
sh start-web.sh start >"$run/verification/infra-02.log" 2>&1
rc=$?
set -e
kill "$holder" 2>/dev/null || true
test "$rc" -ne 0
grep -Eqi 'port|address|failed|error' "$run/verification/infra-02.log"
```

Launcher phải trả mã khác `0`, không in `Ready to sign in.` và log phải chỉ ra lỗi khởi động. Sau đó chạy lại `sh start-web.sh start` để khôi phục lab.

**INFRA-03 — Docker restart:** dùng `docker compose restart` ở ca TLS-06, kiểm tra health, fingerprint và `sh start-web.sh verify`. Nếu cần kiểm tra recreate, chạy `sh start-web.sh start` và ghi riêng loại thao tác.

**Resource management:** gửi một request thân 5 KiB qua HTTPS bằng certificate tin cậy; kỳ vọng `413`, không có stack trace. Sau đó chỉ gửi 20 GET tuần tự, chạy `docker stats --no-stream`, ghi memory/CPU trước và sau. Đây là kiểm tra giới hạn có kiểm soát, không chạy flood/load test.

```sh
python3 -c 'print("x" * 5000)' \
  | curl --cacert "$cert" -i --max-time 10 \
    -H 'Content-Type: application/x-www-form-urlencoded' \
    --data-binary @- https://localhost:1000/login
for i in $(seq 1 20); do
  curl --cacert "$cert" --fail --silent --show-error \
    -o /dev/null https://localhost:1000/login || exit 1
done
docker stats --no-stream websecapp-tls-portal-1 websecapp-tls-nginx-1
```

**LOG-01 — nhật ký:** tạo một lần đăng nhập sai và một lần đúng, rồi xem log trong thời gian ngắn:

```sh
docker compose -f websecapp/compose.yaml logs --no-color --since 5m portal \
  >"$run/verification/portal-log-review.txt"
if grep -Eiq 'DEMO_KEY|student01|csrf|password|LAB-[A-F0-9]{8}|__Host-tls-portal' \
  "$run/verification/portal-log-review.txt"; then
  echo 'LOG-01 FAIL: possible secret in log'
else
  echo 'LOG-01 PASS: no tested credential pattern in log'
fi
```

Đọc lại file trước khi đưa vào báo cáo; nếu log có dữ liệu nhạy cảm thì xóa bản thô, giữ bản đã che và mở finding thay vì đính kèm nguyên văn.

### 6.6. TLS-configuration với testssl.sh

Chỉ chạy với lab cục bộ đang ở cổng 1000. Ghi phiên bản công cụ và thời điểm; không scan target khác.

```sh
tool=$(command -v testssl.sh || command -v testssl || true)
if test -z "$tool"; then
  echo 'testssl.sh: CHƯA THỰC HIỆN'
else
  "$tool" --version | tee "$run/verification/testssl-version.txt"
  "$tool" --warnings batch --color 0 https://localhost:1000/ \
    | tee "$run/verification/testssl-localhost.txt"
fi
```

Đọc các mục giao thức, cipher, certificate, renegotiation, compression và security headers. Không đánh dấu đạt chỉ vì công cụ kết thúc mã `0`; lưu các cảnh báo và đối chiếu chúng với mục tiêu của đồ án. Kết quả `CHƯA THỰC HIỆN` là trạng thái hợp lệ khi máy chưa có công cụ.

### 6.7. Evidence integrity và regression trước/sau

Sau khi đã che password, cookie, CSRF và khóa, tạo manifest chỉ cho bằng chứng được phép chia sẻ:

```sh
find "$run/verification" "$run/traffic" "$run/redacted" -type f -print0 \
  | sort -z | xargs -0 sha256sum > "$run/manifest.sha256"
sha256sum -c "$run/manifest.sha256" | tee "$run/verification/manifest-check.txt"
```

Không tạo manifest trước khi chỉnh sửa file. Nếu file bằng chứng thay đổi sau khi hash, `sha256sum -c` phải báo lỗi; tạo manifest mới cho một lượt đo mới thay vì sửa âm thầm.

Đối chiếu trước/sau bằng cùng certificate, URL, OpenSSL và browser profile:

```sh
sh start-web.sh compare | tee "$run/before/start.txt"
sh start-web.sh status | tee "$run/before/status.txt"
openssl x509 -in "$cert" -noout -dates -ext subjectAltName -fingerprint -sha256 \
  | tee "$run/before/certificate.txt"
sh start-web.sh start | tee "$run/after/start.txt"
sh start-web.sh status | tee "$run/after/status.txt"
sh start-web.sh verify | tee "$run/after/certificate.txt"
```

So sánh cổng, health, fingerprint, V1–V3 và luồng HTTPS. Đóng cổng HTTP không tự chứng minh TLS đã harden hơn; mọi thay đổi phải có dòng cấu hình và bằng chứng trước/sau tương ứng. Cuối lượt, dùng `sh start-web.sh stop` nếu không cần giữ lab.

## 7. Đối chiếu trước và sau

Ở chế độ `compare`, lưu `status` và kết quả mục 4 vào `before/`. Ghi cấu hình và thay đổi dự kiến vào `changes/`. Giữ nguyên địa chỉ HTTPS, nguồn tin cậy, chứng chỉ và bản OpenSSL khi đối chiếu. Sau khi chuyển chế độ ở mục 8, lặp lại các phép xác minh HTTPS và lưu vào `after/`.

| Hạng mục | Trước: `compare` | Sau: `start` | Khi nào chưa đủ căn cứ? |
|---|---|---|---|
| Cổng | Ghi ánh xạ 1000 và 1001, cùng trạng thái hai dịch vụ | Ghi ánh xạ còn lại và kết quả kiểm tra kết nối 1001 | Thiếu `status`, cổng do ứng dụng khác sở hữu hoặc lab chưa healthy |
| TLS | Ghi dấu vân tay, mã thoát và kết quả V1–V3 | Ghi cùng các trường để đối chiếu | Sai chứng chỉ, lệch phiên bản công cụ, timeout hoặc lỗi kết nối |
| Luồng hợp lệ | Ghi kết quả tích hợp HTTPS và HTTP mẫu | Ghi kết quả tích hợp HTTPS | Chỉ có kết quả bắt tay, thiếu xác nhận đăng nhập và đăng xuất |

Hai chế độ dùng cùng cấu hình TLS. Việc đóng cổng HTTP không chứng minh bộ mã hoặc phiên bản TLS đã được gia cố. Nếu kế hoạch đánh giá yêu cầu kết quả công cụ bổ sung mà chưa có, ghi **chưa thực hiện** trong biên bản.

## 8. Đóng HTTP sau buổi trình diễn

Sau khi lưu bằng chứng của chế độ `compare`, chạy từ thư mục gốc:

```sh
sh start-web.sh start
sh start-web.sh status
sh start-web.sh verify
```

Kiểm tra hai dịch vụ healthy, cổng host duy nhất của lab là `127.0.0.1:1000`, và `verify` in cùng dấu vân tay. Trong PowerShell, kiểm tra `Test-NetConnection 127.0.0.1 -Port 1001 -InformationLevel Quiet` trả `False`. Nếu trả `True`, xác định tiến trình đang nghe trước khi kết luận. Thực hiện lại mục 4.2 nếu cần đối chiếu V1–V3. Nếu cần dừng hẳn sau khi ghi kết quả, dùng `sh start-web.sh stop`.

### 8.1. Tiêu chí bàn giao

Không còn lỗi kiểm thử tự động. Đã thử hai chế độ, xác nhận lại HTTPS sau khi đóng cổng HTTP và kiểm tra độc lập các ca thủ công cần trình diễn. Báo cáo chỉ ghi dữ liệu đã quan sát. Lưu kết quả gốc riêng và không đưa khóa, cookie hoặc dữ liệu bắt gói lên Git. Xem [kế hoạch sáu giai đoạn](Ke-hoach-SSL-TLS.md).

## 9. Mẫu biên bản và lần chạy đã ghi nhận

Ghi mã lượt, người thực hiện, UTC, phiên bản công cụ/trình duyệt và thư mục kết quả. Dùng một dòng cho mỗi phép đo:

| Mã ca | Chế độ và UTC | Kỳ vọng | Quan sát và mã thoát/HTTP | Tệp đối chiếu | Kết luận |
|---|---|---|---|---|---|
| V2a | `compare`, … | TLS 1.2, xác minh thành công | … | `before/…` | Đạt / Không đạt / Chưa đủ căn cứ / Chưa chạy |
| V2a | `start`, … | TLS 1.2, xác minh thành công | … | `after/…` | … |

### Lần chạy bản viết lại ngày 29/12/2026

| Nhóm | Quan sát |
|---|---|
| Kiểm thử offline | 45 ca pytest đạt, gồm session hết hạn và bị sửa, log, header, certificate validity/trust/mismatch/fingerprint, chính sách TLS và ranh giới container |
| Ruff | `ruff check websecapp` và `ruff format --check websecapp` đạt |
| Tích hợp | `sh start-web.sh compare` đạt qua Nginx. Hai service healthy; fingerprint được phục vụ là `a306cf771e73e716ba81094749b46aa53c13b385ea31e161ad7f68470f4746d1` trong lượt chạy này |
| Kiểm thử tay | Chưa thực hiện trong lượt này. Dùng mục 6.1–6.7 để ghi bằng chứng Wireshark, trình duyệt, testssl.sh, restart, log và trước/sau |

### Biên bản lịch sử ngày 28/12/2026

Biên bản này thuộc phiên bản trước khi `websecapp/` được viết lại. Không dùng các con số dưới đây làm kết quả nghiệm thu cho bản hiện tại.

Môi trường Windows, Docker Desktop với Linux containers, Compose 5.5.1, OpenSSL 3.6.3. Kiểm thử ngoại tuyến dùng Python 3.11. Flask chạy trong image Python 3.14. Các quan sát dưới đây áp dụng cho bản lab được dựng tại thời điểm kiểm tra.

| Nhóm | Quan sát |
|---|---|
| Pytest | 34 ca WebSecApp và 7 ca hồi quy của ứng dụng Pentest đạt, gồm kiểm tra biểu mẫu cố định, CSRF, tách quyền, đăng xuất và từ chối dữ liệu giả lập bị sửa |
| Docker | Đã kiểm tra lại sau khi đổi cổng. Hai dịch vụ healthy. Chế độ đối chứng công bố HTTP 1001 và HTTPS 1000 trên loopback. Chuyển về mặc định chỉ còn HTTPS 1000. Dấu vân tay giữ nguyên |
| V1 và V3 | OpenSSL từ chối lần lượt do chứng chỉ tự ký chưa tin cậy và do danh tính IP không khớp |
| V2 | TLS 1.2 chọn ECDHE-RSA-AES256-GCM-SHA384. TLS 1.3 chọn TLS_AES_256_GCM_SHA384. Đây là hai phiên đã quan sát, chưa xác định toàn bộ bộ mã máy chủ hỗ trợ |
| E2E | Đăng nhập, xem lịch, từ chối đăng xuất thiếu CSRF, đăng xuất hợp lệ và từ chối cookie đã thu hồi đều đạt |
| Đối chứng | Đã chạy `check_lab.py --compare` qua Nginx. Hai trang nhận cùng dữ liệu mẫu. HTTP trả lịch và không đặt cookie. HTTPS tạo phiên xem lịch mẫu, không mở được lịch riêng và từ chối cookie cũ sau đăng xuất. |
| Bố cục | Chrome headless kiểm tra HTML dựng ngoại tuyến của ba trang, ở 360 và 1280 px. Cả sáu trường hợp có nút hiển thị và không tràn ngang toàn trang |

Chưa nghiệm thu thủ công bàn phím, nút Back và cảnh báo tin cậy của từng trình duyệt. Chưa mô phỏng đầy đủ TLS-04 trên Docker thật. Chưa thu gói Wireshark hoặc chạy testssl.sh. Không dùng biên bản này thay cho kết quả đánh giá trước và sau.
