# Trình tự so sánh cấu hình TLS giữa Nginx và Apache (Baseline và Hardened)

**Mục đích của tài liệu:** hướng dẫn từng bước cách dựng, đo và trình bày phép so sánh giữa cấu hình TLS yếu có chủ đích (**baseline**) và cấu hình đã tăng cường (**hardened**) trên Nginx và Apache. Tài liệu dành cho người mới thực hành đề tài *TLS/SSL Configuration Assessment of Web Servers with testssl.sh*.

> [!IMPORTANT]
> Toàn bộ cấu hình yếu trong tài liệu chỉ được tạo trong **Docker lab cục bộ**, phục vụ học tập và kiểm thử có kiểm soát. Không sao chép cấu hình baseline lên máy chủ thật, không công khai các cổng lab ra Internet và không quét hệ thống ngoài phạm vi được phép. Quy tắc chi tiết nằm trong [Rules of Engagement](Pentest-Rules-of-Engagement.md).

---

## 1. Ý tưởng của phép so sánh

Có thể hình dung TLS như **lớp khóa bảo vệ kết nối HTTPS** giữa trình duyệt và máy chủ. Một máy chủ có thể:

- vẫn chấp nhận phiên bản TLS cũ hoặc bộ mã hóa yếu;
- thiếu một số cấu hình bảo vệ như HSTS;
- công bố quá nhiều thông tin về phần mềm;
- gửi chuỗi chứng chỉ chưa đầy đủ.

Đề tài không nhằm chứng minh “Nginx tốt hơn Apache” hay ngược lại. Đề tài đặt ra hai câu hỏi:

1. **Khi siết cấu hình, các thuộc tính TLS của cùng một máy chủ thay đổi như thế nào?**
2. **Khi được cấu hình theo cùng chính sách, Nginx và Apache cho kết quả giống và khác nhau ở đâu?**

Để trả lời, ta chuẩn bị bốn hồ sơ cấu hình:

| Máy chủ | Hồ sơ baseline | Hồ sơ hardened |
|---|---|---|
| Nginx | Cấu hình yếu có chủ đích | Cấu hình tăng cường theo chính sách an toàn |
| Apache | Cấu hình yếu có chủ đích | Cấu hình tăng cường theo chính sách an toàn |

### 1.1. Cách hiểu đúng về “trước và sau khi harden”

Trong lab, bốn hồ sơ là **bốn container chạy song song**, mỗi hồ sơ có cổng riêng. Ta không sửa trực tiếp `nginx-baseline` để biến nó thành `nginx-hardened`.

Vì vậy, “trước và sau” ở đây là **so sánh giữa hai biến thể tương ứng của cùng ứng dụng**:

- `nginx-baseline` ↔ `nginx-hardened`
- `apache-baseline` ↔ `apache-hardened`

Cách làm này giúp cả bốn mục tiêu luôn sẵn sàng để đối chiếu, không phụ thuộc vào việc phải sửa rồi khôi phục cấu hình.

### 1.2. Ba nguyên tắc khi thực hiện

- **Chỉ đo trên lab cô lập:** dùng các cổng `8443`, `8444`, `9443`, `9444` và HTTP `8080`.
- **Tạo yếu có chủ đích nhưng có kiểm soát:** mỗi điểm yếu phải gắn với một mục trong ma trận quan sát và có cách xác minh.
- **Không lấy dự kiến làm kết quả:** báo cáo chỉ ghi kết quả thực tế lấy từ đầu ra công cụ, kèm tên tệp bằng chứng và thời điểm chạy.

---

## 2. Mô hình lab và địa chỉ kiểm thử

Các dịch vụ được khai báo trong [implement/compose.yaml](../implement/compose.yaml). Cấu hình chi tiết nằm tại:

- Nginx baseline: [implement/nginx/baseline.conf](../implement/nginx/baseline.conf)
- Nginx hardened: [implement/nginx/hardened.conf](../implement/nginx/hardened.conf)
- Apache baseline: [implement/apache/baseline.conf](../implement/apache/baseline.conf)
- Apache hardened: [implement/apache/hardened.conf](../implement/apache/hardened.conf)

| Mã profile | Địa chỉ mặc định | Vai trò |
|---|---|---|
| `nginx-baseline` | `https://localhost:8443` | Nginx cấu hình yếu có chủ đích |
| `apache-baseline` | `https://localhost:8444` | Apache cấu hình yếu có chủ đích |
| `nginx-hardened` | `https://localhost:9443` | Nginx cấu hình tăng cường |
| `apache-hardened` | `https://localhost:9444` | Apache cấu hình tăng cường |
| `http-comparison` | `http://localhost:8080` | HTTP thuần thuộc `nginx-baseline`, dùng đối chứng HTTP và HTTPS |

Có thể xem mỗi profile là một **bàn thử độc lập**:

```text
                      ┌─ nginx-baseline   :8443  (TLS yếu có chủ đích)
                      ├─ apache-baseline  :8444  (TLS yếu có chủ đích)
  testssl.sh ────────>├─ nginx-hardened   :9443  (TLS tăng cường)
  (quét riêng từng    └─ apache-hardened  :9444  (TLS tăng cường)
   cổng)
  curl / openssl  ───>  http://localhost:8080 (HTTP thuần, đối chứng)
```

### 2.1. Vì sao không quét chung một cổng cân bằng tải?

Một lượt `testssl.sh` mở nhiều kết nối TCP. Nếu các kết nối đi qua một cổng cân bằng tải round-robin, mỗi kết nối có thể rơi vào máy chủ khác nhau hoặc cấu hình khác nhau. Khi đó:

- kết quả giao thức, bộ mã, chứng chỉ và lỗ hổng bị trộn;
- không biết phát hiện thuộc Nginx hay Apache;
- không thể dùng kết quả đó để kết luận cho một profile cụ thể.

Vì vậy, mỗi profile phải được quét trực tiếp tại đúng cổng của nó.

### 2.2. Cổng `:8080` dùng để làm gì?

Cổng `http://localhost:8080` không chạy TLS nên **không dùng để quét `testssl.sh`**. Nó minh họa truyền dữ liệu qua HTTP thuần và là đối chứng cho các nội dung như:

- thông tin biểu mẫu có thể quan sát khi không mã hóa;
- thiếu HSTS trên HTTP;
- khác biệt giữa “có HTTPS” và “chỉ có HTTP”.

---

## 3. Ma trận điểm yếu được tạo có chủ đích

Phần này là **thiết kế phép thử**, không phải kết quả đo. Cột “Cách hardened xử lý” mô tả cấu hình đang có trong lab; cột này vẫn cần được xác minh bằng đầu ra `testssl.sh`.

| Nhóm quan sát | Baseline được cấu hình như thế nào? | Mục đích học tập | Cách harden xử lý | Cách kiểm chứng |
|---|---|---|---|---|
| Giao thức TLS cũ | Nginx bật `TLSv1 TLSv1.1 TLSv1.2 TLSv1.3`; Apache bật `+TLSv1 +TLSv1.1 +TLSv1.2 +TLSv1.3` | Quan sát máy chủ vẫn nhận phiên bản TLS lỗi thời dù cũng hỗ trợ TLS 1.3 | Chỉ còn TLS 1.2 và TLS 1.3 | `testssl.sh -p`; `openssl s_client -tls1` / `-tls1_1` |
| Bộ mã và trao đổi khóa yếu | Baseline dùng `DEFAULT:@SECLEVEL=0` để mở lại các lựa chọn cũ | Quan sát cipher CBC, RSA tĩnh hoặc lựa chọn không có forward secrecy | Danh sách bộ mã chỉ gồm `ECDHE` + `AEAD`; TLS 1.3 dùng các suite AEAD | `testssl.sh -E`, `-P`; `openssl s_client -cipher` |
| Thứ tự ưu tiên bộ mã | `ssl_prefer_server_ciphers off` / `SSLHonorCipherOrder off` | Quan sát máy chủ để máy khách chọn bộ mã | Bật ưu tiên phía máy chủ | `-P`; đối chiếu cấu hình |
| OpenSSL chặn phiên bản cũ | Container baseline nạp `openssl-legacy.cnf` có `MinProtocol = None` và `CipherString = DEFAULT@SECLEVEL=0` | Nếu không hạ mức thư viện, máy chủ baseline có thể không thực sự phục vụ TLS 1.0/1.1 dù tệp cấu hình đã bật | Hardened dùng mặc định an toàn của thư viện | Kiểm tra phiên bản thư viện và kết quả bắt tay |
| Chuỗi chứng chỉ | Baseline phục vụ `server.crt` (chỉ có chứng chỉ lá, thiếu Intermediate CA) | Quan sát cảnh báo chuỗi không đầy đủ khi chỉ tin Root CA lab | Hardened phục vụ `fullchain.pem` gồm chứng chỉ lá và Intermediate CA | `openssl s_client -CAfile`; `testssl.sh -S` |
| HSTS và tiêu đề bảo mật | Baseline không cấu hình HSTS hoặc các tiêu đề bảo mật chính | Quan sát thiếu lớp bảo vệ phía trình duyệt | Hardened thêm HSTS, `nosniff`, `X-Frame-Options`, `Referrer-Policy`, CSP | `curl -D -`; `testssl.sh -h --assume-http` |
| Nén HTTP | Baseline bật `gzip on` (Nginx) hoặc `SetOutputFilter DEFLATE` (Apache) | Tạo bối cảnh để công cụ đưa ra cảnh báo liên quan BREACH; cần sàng lọc dương tính giả | Hardened tắt nén ở Nginx; Apache cấu hình không bật bộ lọc nén trong profile hardened | `curl -H "Accept-Encoding: gzip"` kiểm tra header `Content-Encoding` |
| Lộ thông tin máy chủ | Nginx `server_tokens on`; Apache `ServerTokens Full`, `ServerSignature On` | Quan sát banner phiên bản giúp kẻ tấn công trinh sát | Nginx `server_tokens off`; Apache `ServerTokens Prod`, `ServerSignature Off` | Xem header `Server`; đầu ra `-S`/`-h` |
| Cookie phiên | Script kiểm thử kỳ vọng baseline không đáp ứng đủ cờ bảo mật, hardened đáp ứng `Secure` và `HttpOnly` | Liên hệ giữa TLS với thuộc tính cookie phiên | Kiểm tra phản hồi cookie của hai profile hardened | `verify-poc.sh`; `curl -D -` |
| 0-RTT | Nginx hardened đặt `ssl_early_data off`; Apache không bật tương đương trong cấu hình xem xét | Tránh dữ liệu sớm bị xử lý lặp lại ở thao tác thay đổi dữ liệu | Kiểm tra bằng OpenSSL sau khi tạo vé phiên | Script `verify-poc.sh` hoặc lệnh OpenSSL thủ công |

> [!NOTE]
> **Các yếu tố được thay đổi theo “gói cấu hình” chứ không phải từng biến riêng lẻ.** Giữa baseline và hardened có nhiều khác biệt cùng lúc: giao thức, cipher, chứng chỉ, nén, tiêu đề và banner. Vì vậy, kết quả diff cho biết **cấu hình hardened khác baseline ở đâu**, không đủ để quy kết từng thay đổi riêng lẻ là nguyên nhân duy nhất làm một dòng kết quả thay đổi. Muốn tách từng nhân tố, cần thiết kế thêm các profile chỉ khác một thiết lập.

### 3.1. Vì sao baseline vẫn bật TLS 1.3 nhưng gọi là “yếu”?

Bật TLS 1.3 chỉ có nghĩa máy chủ *cũng hỗ trợ* giao thức mới. Nó không xóa việc máy chủ vẫn chấp nhận:

- TLS 1.0 và TLS 1.1;
- cipher yếu hoặc trao đổi khóa tĩnh RSA;
- chuỗi chứng chỉ chưa đầy đủ;
- thiếu HSTS và nén HTTP.

Đây là một điểm nhấn tốt khi trình bày: **an toàn phụ thuộc vào cấu hình tối thiểu mà máy chủ chấp nhận, không chỉ vào phiên bản mới nhất mà nó có thể thương lượng.**

### 3.2. Vì sao phải dùng `openssl-legacy.cnf`?

OpenSSL 3.x trên Debian/Ubuntu thường mặc định chặn TLS 1.0/1.1 và cipher yếu (`@SECLEVEL=2`). Nếu chỉ bật trong tệp cấu hình Nginx/Apache mà không hạ mức thư viện, máy chủ baseline có thể không thực sự phục vụ các lựa chọn cũ.

Hai container baseline vì vậy nạp tệp cấu hình OpenSSL nội bộ có:

```ini
[system_default_section]
MinProtocol = None
CipherString = DEFAULT@SECLEVEL=0
```

Mục đích là để phép thử có thể quan sát được cấu hình lỗi thời một cách thực tế. Không dùng tệp này cho môi trường thật.

---

## 4. Chuẩn bị trước khi chạy

### 4.1. Phạm vi và điều kiện

Ghi vào phần đầu báo cáo:

- Người thực hiện và ngày giờ chạy theo UTC.
- Phạm vi: chỉ các cổng lab trên máy cục bộ.
- Xác nhận không quét tên miền công khai hoặc hệ thống ngoài phạm vi.
- Môi trường chạy: Windows + WSL 2 Ubuntu, Docker Desktop; mã nguồn đặt trên hệ thống tệp `ext4` của Ubuntu, không chạy trực tiếp từ `/mnt/c/...`.

Lý do tránh `/mnt/c/...`: quyền tệp, khóa riêng và đường dẫn có khoảng trắng dễ gây lỗi khi dựng lab. Xem chi tiết trong [implement/README.md](../implement/README.md).

### 4.2. Công cụ cần có

- WSL 2 Ubuntu có Docker Compose.
- Git, OpenSSL 3, curl.
- `testssl.sh` bản cài đặt hoặc Docker image `drwetter/testssl.sh:3.2` mà script sử dụng.

Trước khi đo, ghi lại phiên bản thực tế:

```bash
docker --version
docker compose version
openssl version -a
git -C ~/projects/<tên-repo> rev-parse --short HEAD
```

Không ghi phiên bản dự kiến nếu chưa kiểm tra.

### 4.3. Chuẩn bị thư mục lab

Mở Ubuntu WSL 2, làm việc trong thư mục `ext4`, ví dụ:

```bash
mkdir -p ~/projects
cd ~/projects/<tên-repo>/implement
```

Tên `<tên-repo>` tùy theo thư mục bạn đã clone hoặc sao chép. Không đặt lab trong `/mnt/c/`.

Tạo tệp biến môi trường cục bộ nếu cần:

```bash
cp .env.example .env
```

Cấp quyền thực thi cho các script:

```bash
chmod +x certs/gen-certs.sh scripts/run-testssl.sh scripts/verify-poc.sh
```

---

## 5. Trình tự thực hiện chi tiết

### Bước 1 — Sinh bộ chứng chỉ PKI nội bộ

Chạy:

```bash
./certs/gen-certs.sh
```

Script tạo:

- Root CA và Intermediate CA nội bộ.
- Chứng chỉ máy chủ `server.crt`, khóa riêng `server.key`.
- Chuỗi `fullchain.pem` gồm chứng chỉ máy chủ và Intermediate CA.
- Chứng chỉ máy chủ có SAN cho `DNS:localhost` và `IP:127.0.0.1`.

Ghi nhận thông tin công khai của chứng chỉ để đưa vào báo cáo:

```bash
openssl x509 -in certs/out/server.crt -noout \
  -subject -issuer -dates -ext subjectAltName -fingerprint -sha256
```

**Lưu ý:**

- Không ghi nội dung khóa riêng hoặc đưa tệp `.key` vào báo cáo hay Git.
- Root CA và Intermediate CA là của lab. Khi quét, dùng `--add-ca certs/out/ca.crt` để phân biệt lỗi tin cậy do CA nội bộ với lỗi chuỗi chứng chỉ thực sự.
- Baseline dùng `server.crt`, còn hardened dùng `fullchain.pem`. Đây là một khác biệt có chủ đích cần đưa vào phần giải thích.

### Bước 2 — Khởi động bốn profile và ghi nhận trạng thái

```bash
docker compose up -d --build
docker compose ps
```

Ghi lại trạng thái các container. Sau đó chụp nhanh mã băm cấu hình để biết báo cáo ứng với phiên bản cấu hình nào:

```bash
sha256sum compose.yaml \
  nginx/baseline.conf nginx/hardened.conf \
  apache/baseline.conf apache/hardened.conf
```

Nên lưu kết quả vào thư mục bằng chứng hoặc ghi vào phần phụ lục báo cáo. Không sửa cấu hình trong lúc đang quét.

### Bước 3 — Kiểm tra sẵn sàng từng cổng

Trước khi quét, xác nhận các cổng phản hồi. Lưu ý baseline dùng chuỗi chứng chỉ thiếu Intermediate CA nên nếu kiểm tra bằng `curl` nghiêm ngặt có thể bị từ chối. Khi cần xem tiêu đề của baseline, dùng `-k` có chủ đích và ghi rõ lý do; **không dùng `-k` cho bước xác minh danh tính**.

Ví dụ kiểm tra nhanh trang trả về:

```bash
curl -kIsS https://localhost:8443/ | head
curl -kIsS https://localhost:8444/ | head
curl --cacert certs/out/ca.crt -sS https://localhost:9443/ | head
curl --cacert certs/out/ca.crt -sS https://localhost:9444/ | head
```

HTTP thuần:

```bash
curl -sS http://localhost:8080/ | head
```

Nếu môi trường WSL 2 gặp lỗi `localhost` phân giải sang IPv6, dùng `--ip 127.0.0.1` cho `run-testssl.sh` hoặc `127.0.0.1` cho OpenSSL.

### Bước 4 — Quét baseline trước để ghi nhận hiện trạng

Chạy `testssl.sh` cho từng baseline, lưu đủ đầu ra. Có thể quét toàn bộ bốn profile trong một lệnh, nhưng khi trình bày nên tách theo giai đoạn:

```bash
# Quét riêng từng baseline
./scripts/run-testssl.sh --target nginx-baseline --full
./scripts/run-testssl.sh --target apache-baseline --full
```

Nếu cần bản nhanh để trình diễn:

```bash
./scripts/run-testssl.sh --target nginx-baseline --fast
./scripts/run-testssl.sh --target apache-baseline --fast
```

Script lưu đầu ra theo tên profile trong `pentest-results/raw/`, gồm `json`, `html`, `csv`, `log`. Đây là bằng chứng gốc; không chỉnh sửa nội dung các tệp này.

Các nhóm thông tin cần rút ra từ baseline:

- Giao thức nào được chấp nhận?
- Những bộ mã nào xuất hiện, đặc biệt nhóm CBC, RSA tĩnh hoặc nhóm yếu?
- Có forward secrecy trên các bộ mã được chấp nhận không?
- Chứng chỉ có đầy đủ chuỗi không?
- HSTS, tiêu đề bảo mật và nén HTTP ở trạng thái nào?
- Banner máy chủ có lộ phiên bản không?
- Công cụ báo lỗ hổng nào và mức độ ra sao?

### Bước 5 — Xác minh thủ công các điểm yếu baseline

Chạy kịch bản PoC của lab:

```bash
./scripts/verify-poc.sh
```

Kịch bản này kiểm tra các hành vi được thiết kế:

- Baseline chấp nhận TLS 1.0; baseline chấp nhận cipher tĩnh `AES128-SHA`; baseline không đủ điều kiện xác minh chuỗi khi chỉ tin Root CA.
- Hardened từ chối TLS 1.0/1.1, từ chối `AES128-SHA`, xác minh chuỗi thành công.
- Baseline thiếu HSTS, bật nén, cookie thiếu cờ bảo mật; hardened có HSTS, tắt nén, cookie có cờ bảo mật.
- Hardened từ chối 0-RTT.

> [!NOTE]
> Trong `verify-poc.sh`, dòng `[PASS]` có nghĩa **“lab hoạt động đúng như thiết kế phép thử”**, không có nghĩa “máy chủ baseline an toàn”. Ví dụ dòng “nginx-baseline accepts legacy TLS 1.0” là `[PASS]` khi baseline thực sự chấp nhận TLS 1.0, vì đó là điều kiện cần để chứng minh điểm yếu có thể tái lập. Khi viết báo cáo, phải diễn giải lại theo bối cảnh bảo mật.

Nếu muốn xác minh thủ công từng phần, có thể dùng các lệnh sau.

**Kiểm tra TLS 1.0:**

```bash
# Baseline: kỳ vọng bắt tay được (cấu hình yếu được thiết kế để chấp nhận)
OPENSSL_CONF=nginx/openssl-legacy.cnf openssl s_client \
  -connect 127.0.0.1:8443 -servername localhost -tls1 </dev/null

# Hardened: kỳ vọng bị từ chối
OPENSSL_CONF=nginx/openssl-legacy.cnf openssl s_client \
  -connect 127.0.0.1:9443 -servername localhost -tls1 </dev/null
```

**Kiểm tra cipher tĩnh RSA:**

```bash
# Baseline: kỳ vọng chấp nhận
OPENSSL_CONF=nginx/openssl-legacy.cnf openssl s_client \
  -connect 127.0.0.1:8443 -servername localhost -tls1_2 \
  -cipher 'AES128-SHA:@SECLEVEL=0' </dev/null

# Hardened: kỳ vọng bị từ chối
OPENSSL_CONF=nginx/openssl-legacy.cnf openssl s_client \
  -connect 127.0.0.1:9443 -servername localhost -tls1_2 \
  -cipher 'AES128-SHA:@SECLEVEL=0' </dev/null
```

**Kiểm tra chuỗi chứng chỉ:**

```bash
# Baseline dùng chứng chỉ lá, thiếu Intermediate: kỳ vọng xác minh nghiêm ngặt thất bại
openssl s_client -connect 127.0.0.1:8443 -servername localhost \
  -CAfile certs/out/ca.crt -verify_return_error </dev/null

# Hardened dùng fullchain: kỳ vọng xác minh thành công
openssl s_client -connect 127.0.0.1:9443 -servername localhost \
  -CAfile certs/out/ca.crt -verify_return_error </dev/null
```

**Kiểm tra tiêu đề, HSTS, nén:**

```bash
# Baseline: dùng -k vì chuỗi chưa đầy đủ; xem HSTS và Content-Encoding
curl -skD - -o /dev/null -H "Accept-Encoding: gzip" https://localhost:8443/

# Hardened: xác minh chuỗi bằng CA lab và xem tiêu đề
curl -sSD - -o /dev/null --cacert certs/out/ca.crt \
  -H "Accept-Encoding: gzip" https://localhost:9443/
```

Làm tương tự với cổng `8444` và `9444` của Apache.

### Bước 6 — Quét các profile hardened

Sau khi đã có hiện trạng baseline, quét hai profile đã tăng cường bằng cùng phương pháp:

```bash
./scripts/run-testssl.sh --target nginx-hardened --full
./scripts/run-testssl.sh --target apache-hardened --full
```

Điều kiện công bằng:

- Cùng phiên bản `testssl.sh`.
- Cùng bộ cờ kiểm tra.
- Cùng thời điểm tương đối, cùng môi trường mạng.
- Không thay đổi cấu hình giữa các lượt.

Có thể chạy lại một lượt nếu kết quả bất thường hoặc có cảnh báo timeout; lưu cả lượt bất thường để giải thích, không xóa mất bằng chứng.

### Bước 7 — So sánh theo hai trục

#### Trục A: Cùng máy chủ, baseline ↔ hardened

Mục đích: xem việc harden đã thay đổi những gì trên cùng một phần mềm máy chủ.

- `nginx-baseline` ↔ `nginx-hardened`
- `apache-baseline` ↔ `apache-hardened`

Điền bảng sau từ kết quả thực tế; không điền trước “đạt/không đạt” khi chưa có bằng chứng.

| Hạng mục | Nginx baseline | Nginx hardened | Thay đổi quan sát được | Bằng chứng |
|---|---|---|---|---|
| Giao thức TLS | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp, dòng/khóa JSON]` |
| Bộ mã yếu/cũ | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Forward secrecy | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Ưu tiên bộ mã | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Chuỗi chứng chỉ | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| HSTS/tiêu đề bảo mật | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Nén HTTP | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Banner máy chủ | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |
| Lỗ hổng/cảnh báo | `[Điền từ kết quả]` | `[Điền từ kết quả]` | `[Mô tả]` | `[Tên tệp]` |

Làm bảng tương tự cho cặp Apache. Có thể dùng đúng thứ tự hạng mục để người đọc dễ đối chiếu chéo.

#### Trục B: Cùng mức cấu hình, Nginx ↔ Apache

Mục đích: kiểm tra hai máy chủ có thể hiện chính sách TLS tương tự nhau khi được cấu hình cùng mục tiêu hay không.

- `nginx-baseline` ↔ `apache-baseline`
- `nginx-hardened` ↔ `apache-hardened`

| Hạng mục | Nginx baseline | Apache baseline | Nhận xét | Nginx hardened | Apache hardened | Nhận xét |
|---|---|---|---|---|---|---|
| Giao thức TLS | `[Điền]` | `[Điền]` | `[Giống/khác và lý do]` | `[Điền]` | `[Điền]` | `[Giống/khác và lý do]` |
| Bộ mã yếu/cũ | `[Điền]` | `[Điền]` | `[Giống/khác]` | `[Điền]` | `[Điền]` | `[Giống/khác]` |
| Forward secrecy | `[Điền]` | `[Điền]` | `[Giống/khác]` | `[Điền]` | `[Điền]` | `[Giống/khác]` |
| Chứng chỉ/chuỗi | `[Điền]` | `[Điền]` | `[Giống/khác]` | `[Điền]` | `[Điền]` | `[Giống/khác]` |
| HSTS/tiêu đề | `[Điền]` | `[Điền]` | `[Giống/khác]` | `[Điền]` | `[Điền]` | `[Giống/khác]` |
| Banner | `[Điền]` | `[Điền]` | `[Giống/khác]` | `[Điền]` | `[Điền]` | `[Giống/khác]` |

Không kết luận “Nginx tốt hơn Apache” hoặc ngược lại chỉ từ một dòng khác nhau. Cần kiểm tra:

- Tệp cấu hình tương ứng có thực sự giống chính sách không?
- Phiên bản phần mềm và thư viện TLS có khác nhau không?
- Sự khác biệt là do máy chủ hay do cách công cụ hiển thị?
- Có tiêu đề nào đến từ ứng dụng phía sau proxy (ví dụ `Server` do backend trả về) không?

#### Trục C: Đối chứng HTTP thuần

Dùng `curl` và `verify-poc.sh` kiểm tra `http://localhost:8080`:

- Trang HTTP có trả nội dung bình thường không?
- Có thiếu HSTS không?
- Dữ liệu biểu mẫu có thể xem được khi không có TLS không?

Đây là minh họa cho khác biệt HTTP/HTTPS, không phải kết quả TLS của một máy chủ HTTPS.

### Bước 8 — Phân loại phát hiện trước khi viết kết luận

Mỗi dòng công cụ nên được phân loại thành một trong các nhóm:

| Nhóm | Ví dụ | Cách xử lý trong báo cáo |
|---|---|---|
| Sai cấu hình có chủ đích trong baseline | TLS 1.0/1.1, cipher yếu, thiếu HSTS, nén HTTP, banner chi tiết | Nêu là phát hiện trên baseline; đối chiếu cấu hình hardened để thấy thay đổi |
| Ngoại lệ hạ tầng lab | CA nội bộ không có CRL/OCSP; cảnh báo liên quan tin cậy CA | Ghi rõ lý do lab, phân biệt với lỗi chứng chỉ thật |
| Khác biệt còn lại cần giải thích | Banner do ứng dụng/backend; khác biệt nhỏ giữa hai máy chủ | Không bỏ qua; kiểm tra phản hồi thực tế và cấu hình |
| Cảnh báo công cụ hoặc dữ liệu chưa đủ | Timeout, không kết nối được, thiếu đầu ra `-E`/`-U` | Chạy lại hoặc ghi “chưa đủ dữ liệu”, không tự kết luận |

---

## 6. Khung trình bày trong báo cáo

### 6.1. Cấu trúc mục thực hành đề xuất

Tùy bố cục báo cáo hiện có, có thể dùng khung sau cho chương thực hành:

1. **Mục tiêu và phạm vi**
   - Hai câu hỏi nghiên cứu.
   - Xác nhận chỉ kiểm thử trong lab.
2. **Thiết kế thí nghiệm**
   - Sơ đồ bốn profile và địa chỉ cổng.
   - Bảng điểm yếu được tạo có chủ đích.
   - Giải thích baseline và hardened là hai biến thể chạy song song.
3. **Chuẩn bị môi trường**
   - Hệ điều hành, Docker, OpenSSL, phiên bản testssl.sh.
   - PKI nội bộ, SAN, chứng chỉ dùng cho baseline/hardened.
4. **Quy trình đo**
   - Lệnh quét, cờ sử dụng, thời gian chạy, tệp đầu ra.
   - Xác minh thủ công bằng OpenSSL/curl.
5. **Kết quả baseline**
   - Bảng các hạng mục và trích dẫn bằng chứng.
6. **Kết quả hardened**
   - Bảng cùng hạng mục để so sánh.
7. **So sánh và thảo luận**
   - Trục A: từng máy chủ trước/sau.
   - Trục B: Nginx và Apache ở cùng mức.
   - Trục C: HTTP thuần.
   - Giải thích nguyên nhân dựa trên tệp cấu hình.
8. **Giới hạn và kết luận**
   - Những gì đã chứng minh được.
   - Những gì công cụ không kiểm tra được.
   - Hạn chế của phép thử.

### 6.2. Mẫu đoạn văn mô tả một khác biệt

Sao chép mẫu dưới đây và thay phần trong ngoặc bằng dữ liệu thật:

> Ở profile `nginx-baseline` (`https://localhost:8443`), `testssl.sh` ghi nhận `[kết quả thực tế]` trong tệp `[tên tệp bằng chứng]`. Sau khi đối chiếu [baseline.conf](../implement/nginx/baseline.conf), nhóm xác định thiết lập `[tên thiết lập]` cho phép hành vi này. Ở profile `nginx-hardened` (`https://localhost:9443`), cùng phép kiểm tra ghi nhận `[kết quả thực tế]` trong `[tên tệp bằng chứng]`, tương ứng với việc [hardened.conf](../implement/nginx/hardened.conf) giới hạn `[thiết lập]`. Kết luận: trong phạm vi phiên bản và thời điểm kiểm thử đã ghi, việc harden đã `[loại bỏ/giảm/thay đổi]` hành vi trên.

Với so sánh hai máy chủ:

> Ở cùng mức hardened, `nginx-hardened` ghi nhận `[kết quả]` và `apache-hardened` ghi nhận `[kết quả]`. Hai cấu hình đều `[điểm giống]`; điểm khác duy nhất quan sát được là `[điểm khác]`. Đối chiếu tệp cấu hình và đầu ra `[bằng chứng]`, nhóm nhận thấy `[nguyên nhân/giới hạn hiểu biết]`. Vì vậy, phép thử cho thấy `[kết luận]` nhưng chưa đủ căn cứ để khẳng định toàn bộ máy chủ này an toàn hơn máy chủ kia.

### 6.3. Bảng tổng hợp kết quả mẫu

Điền từ đầu ra thực tế:

| Hạng mục | Nginx baseline | Apache baseline | Nginx hardened | Apache hardened | Kết luận của nhóm |
|---|---|---|---|---|---|
| Giao thức chấp nhận | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Cipher yếu/cũ | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Forward secrecy | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Chuỗi chứng chỉ | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| HSTS | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Nén HTTP | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Banner `Server` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |
| Lỗ hổng/cảnh báo nổi bật | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` | `[Điền]` |

Nếu báo cáo có mục “Đánh giá đạt/không đạt”, nên định nghĩa tiêu chí trước khi nhìn kết quả, ví dụ:

- **Đạt về giao thức:** chỉ chấp nhận TLS 1.2/1.3.
- **Đạt về bộ mã:** không còn nhóm yếu theo tiêu chí đã nêu; ưu tiên `ECDHE` + `AEAD`; ghi rõ tiêu chí nếu có ngoại lệ.
- **Đạt về chứng chỉ:** chuỗi xác minh được với CA lab và tên khớp SAN.
- **Đạt về HTTP:** HSTS và các tiêu đề bảo mật theo thiết kế; ghi nhận riêng cảnh báo CA nội bộ/OCSP.
- **Chưa đủ dữ liệu:** khi thiếu đầu ra hoặc công cụ timeout, không tự cho đạt.

---

## 7. Kịch bản trình diễn ngắn trước lớp

Mục tiêu: trong vài phút cho người xem thấy rõ “cấu hình yếu được tạo ra sao, đã siết lại thế nào và bằng chứng nằm ở đâu”.

| Thời lượng gợi ý | Thao tác | Điều cần nói |
|---|---|---|
| 30 giây | Mở sơ đồ bốn cổng | Bốn profile độc lập; không quét chung cổng round-robin |
| 30 giây | Chỉ vào bảng điểm yếu | Baseline cố ý cho phép TLS cũ, cipher yếu, thiếu HSTS, nén, banner chi tiết |
| 60 giây | Chạy `./scripts/verify-poc.sh` | Giải thích `[PASS]` là “đúng hành vi lab”, không phải baseline an toàn |
| 60 giây | Chạy `./scripts/run-testssl.sh --target nginx-baseline --fast` và `nginx-hardened --fast` | Cùng lệnh, cùng công cụ; kết quả lưu vào `pentest-results/raw/` |
| 60 giây | Mở hai tệp đầu ra, chỉ phần giao thức/cipher/chứng chỉ | Trên baseline thấy vấn đề; trên hardened thấy cấu hình đã giới hạn |
| 30 giây | Chạy một lệnh `openssl s_client` TLS 1.0 với baseline và hardened | Baseline bắt tay được, hardened từ chối |
| 30 giây | Trình bày bảng diff | Nêu rõ khác biệt do gói cấu hình, không suy diễn quá mức về từng thiết lập |
| 30 giây | Nêu giới hạn | `testssl.sh` không thay thế kiểm thử ứng dụng; kết quả gắn với phiên bản và thời điểm |

**Mẹo trình bày:** nếu thầy/cô hỏi “bật tắt cái này lộ gì?”, hãy trả lời theo cặp: **thiết lập trong tệp cấu hình → hành vi quan sát được → bằng chứng → rủi ro/ý nghĩa → cách hardened xử lý**. Tránh nói chung chung kiểu “bật cái đó thì yếu”.

---

## 8. Những lỗi thường gặp và cách xử lý

| Tình huống | Nguyên nhân có thể | Cách xử lý |
|---|---|---|
| `testssl.sh` báo không nhận ra chứng chỉ tin cậy | Dùng CA nội bộ, chưa thêm `--add-ca` | Dùng `--add-ca certs/out/ca.crt`; phân biệt lỗi CA với lỗi chuỗi chứng chỉ |
| Baseline không bắt tay được TLS 1.0 | OpenSSL 3.x chặn mặc định; chưa nạp cấu hình legacy | Kiểm tra container có nạp `openssl-legacy.cnf`; phía client dùng `OPENSSL_CONF=...` khi cần |
| `curl` từ chối HTTPS trên baseline | Chứng chỉ thiếu Intermediate CA | Dùng `-k` chỉ để xem tiêu đề/kiểm tra nội dung; không dùng `-k` để kết luận chuỗi hợp lệ |
| Quét `localhost` bị lỗi kết nối trong WSL 2 | `localhost` phân giải sang IPv6 hoặc container chưa sẵn sàng | Thử `--ip 127.0.0.1`, kiểm tra `docker compose ps`, chờ cổng sẵn sàng |
| Kết quả giữa hai lần chạy khác nhau | Cấu hình bị sửa, container đổi IP/phiên bản, mạng chập chờn | Khóa cấu hình, ghi mã băm và phiên bản, ghi lại thời điểm; chạy lại khi cần |
| Có cảnh báo trên hardened | Có thể là ngoại lệ CA nội bộ/OCSP, banner do backend, hoặc cấu hình chưa khít | Đối chiếu đầu ra gốc, cấu hình và phản hồi thực tế; không xóa cảnh báo tùy tiện |
| Quét thấy kết quả lạ qua cùng một cổng | Có cân bằng tải hoặc nhiều tiến trình cùng phản hồi | Quét từng cổng/profile trực tiếp; kiểm tra tiến trình đang lắng nghe |

---

## 9. Checklist trước khi hoàn tất báo cáo

- [ ] Đã xác nhận phạm vi lab và không quét hệ thống ngoài phạm vi.
- [ ] Đã ghi ngày giờ UTC, hệ điều hành, phiên bản Docker/OpenSSL/testssl.sh.
- [ ] Đã sinh PKI lab và lưu thông tin công khai của chứng chỉ, không đưa khóa riêng vào báo cáo.
- [ ] Đã ghi mã băm các tệp cấu hình và nhận diện đúng bốn profile.
- [ ] Đã quét hoặc kiểm tra riêng từng profile, không quét chung cổng cân bằng tải.
- [ ] Đã lưu đầu ra gốc `json`, `html`, `csv`, `log` cho các profile được dùng trong báo cáo.
- [ ] Đã chạy xác minh thủ công bằng `openssl`/`curl` và hiểu `[PASS]` trong `verify-poc.sh`.
- [ ] Đã lập bảng so sánh trong từng máy chủ (baseline ↔ hardened).
- [ ] Đã lập bảng so sánh Nginx ↔ Apache ở cùng mức cấu hình.
- [ ] Đã ghi rõ các ngoại lệ lab (CA nội bộ, CRL/OCSP nếu có) thay vì che cảnh báo.
- [ ] Mọi kết luận đều có bằng chứng và giới hạn rõ ràng.
- [ ] Đã dừng lab sau khi hoàn tất (nếu không cần giữ lại để chụp hình bổ sung).

Dừng lab:

```bash
docker compose down
```

Lệnh này dừng và xóa container, mạng của lab; tệp chứng chỉ trong `certs/out/` vẫn còn trên đĩa. Kiểm tra lại trạng thái trước khi kết thúc buổi thực hành.

---

## 10. Tóm tắt một trang

1. **Tạo phòng thí nghiệm:** bốn profile độc lập trên bốn cổng `8443`, `8444`, `9443`, `9444`; thêm HTTP `8080` để đối chứng.
2. **Cố ý tạo baseline yếu trong lab:** nới giao thức/cipher bằng `@SECLEVEL=0`, thiếu HSTS, bật nén, lộ banner, dùng chứng chỉ lá thiếu Intermediate CA.
3. **Tạo hardened tương ứng:** chỉ TLS 1.2/1.3, bộ mã ECDHE+AEAD, bật HSTS và tiêu đề bảo mật, tắt nén, ẩn banner, dùng `fullchain.pem`.
4. **Quét baseline trước:** lưu bằng chứng `testssl.sh`, ghi kết quả thực tế; xác minh thủ công bằng OpenSSL/curl.
5. **Quét hardened sau:** cùng công cụ, cùng bộ kiểm tra, cùng cách; đối chiếu kết quả.
6. **So sánh hai trục:** từng máy chủ trước/sau, rồi Nginx với Apache ở cùng mức cấu hình.
7. **Viết báo cáo có bằng chứng:** mỗi khác biệt gắn với tệp cấu hình, đầu ra công cụ, giới hạn và kết luận.
8. **Nhớ giới hạn:** baseline chỉ là mô phỏng trong lab; `testssl.sh` không đánh giá toàn bộ bảo mật ứng dụng; bật thêm TLS mới không xóa được cấu hình cũ yếu.

---

## Tài liệu liên quan

- [Hướng dẫn dựng lab Pentest](../implement/README.md)
- [Báo cáo Pentest tổng hợp](Pentest-Report.md)
- [Quy tắc tham chiến](Pentest-Rules-of-Engagement.md)
- [Hướng dẫn testssl.sh cho cổng sinh viên](../implement/Pentest-Testssl.md)
- [Cấu hình Docker Compose của lab](../implement/compose.yaml)
