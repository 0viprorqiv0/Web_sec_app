# Runbook Vận hành `testssl.sh` và Hỏi Đáp Bảo vệ Đồ án Pentest

**Đề tài:** TLS/SSL Configuration Assessment of Web Servers with `testssl.sh`  
**Vai trò tài liệu:** Cẩm nang thực hành quét kiểm thử trên WSL 2, tra cứu cơ chế lỗ hổng mật mã, sàng lọc dương tính giả (False-Positive Triage), xác minh PoC thủ công và chuẩn bị phản biện trước hội đồng.  
**Tài liệu liên kết:** [Báo cáo Pentest](Pentest-Report.md) · [Quy tắc tham chiến (RoE)](Pentest-Rules-of-Engagement.md) · [Kế hoạch triển khai nhóm](Team-Kickoff-Plan.md) · [Hướng dẫn dựng lab](../implement/README.md)

---

## 1. Thiết lập trên WSL 2 và Cơ chế OpenSSL 3.5 (`@SECLEVEL`)

### 1.1. Quy tắc môi trường WSL 2 (Tránh bẫy đường dẫn và quyền tệp)

- **Làm việc trên hệ thống tệp Linux `ext4` của WSL 2** (ví dụ `~/projects/Web_sec_app`), hạn chế chạy Docker bind-mount hoặc script sinh khóa từ `/mnt/c/Users/.../pentest prj/Web_sec_app` vì đường dẫn có dấu cách dễ gây lỗi script nếu quên dấu ngoặc kép và phân vùng NTFS (DrvFs) cấp quyền mặc định `0777` khiến OpenSSL/mTLS từ chối đọc khóa riêng.
- **Công cụ cần có trong Ubuntu WSL 2:**
  - `testssl.sh` (khuyến nghị bản phát hành mới nhất từ GitHub `testssl/testssl.sh` kèm thư mục `./bin/` chứa OpenSSL tĩnh, hoặc gói hệ thống nếu đủ tính năng).
  - Công cụ phụ trợ đối chứng: `openssl` (3.x), `curl`, `jq`, `dnsutils` (`bind9-dnsutils`), `bsdextrautils`, `procps`, và `tshark`/`tcpdump` (tùy chọn để bắt gói tin minh họa HTTP thuần vs TLS).

```bash
# Kiểm tra nhanh các công cụ trong Ubuntu WSL 2
openssl version
curl --version | head -n 1
jq --version
./testssl.sh --version   # hoặc: testssl.sh --version
```

### 1.2. Tại sao `testssl.sh` vẫn quét được lỗi cũ dù Ubuntu dùng OpenSSL 3.5?

Trên Ubuntu/Debian hiện đại (OpenSSL 3.x), mức bảo mật mặc định **`@SECLEVEL=2`** đã vô hiệu hóa SSLv2, SSLv3, TLS 1.0, TLS 1.1, khóa RSA `< 2048` bit, RC4, 3DES và các cipher yếu khác. Tuy nhiên, `testssl.sh` không phụ thuộc mù quáng vào OpenSSL mặc định của hệ điều hành mà kết hợp **hai cơ chế**:

1. **Pure Bash Sockets (kiểm tra độc lập thư viện):** Phần lớn phép thử giao thức (`-p`), thứ tự cipher (`-P`), liệt kê từng cipher (`-E`), và nhiều thăm dò lỗ hổng (`-U`: Heartbleed, CCS Injection, ROBOT, Ticketbleed, TLS_FALLBACK_SCSV, POODLE, SWEET32, DROWN...) tự dựng gói byte `ClientHello` và phân tích `ServerHello`/`Alert` trực tiếp qua TCP socket của Bash. Nhờ đó, máy quét **không bị `@SECLEVEL=2` của OpenSSL hệ thống che khuất kết quả**.
2. **Bundled Static OpenSSL (`./bin/openssl.Linux.*`):** Với các phép kiểm tra cần bắt tay đầy đủ hoặc cần tương tác cipher cũ, `testssl.sh` tự động ưu tiên bản OpenSSL tĩnh biên dịch kèm hỗ trợ SSLv2/v3 và cipher yếu trong thư mục `./bin/` (có thể chỉ định tường minh bằng `--openssl /path/to/openssl`).
3. **Lưu ý tránh dùng nhầm `--ssl-native` khi quét Baseline:** Cờ `--ssl-native` ép `testssl.sh` dùng `openssl` mặc định của hệ thống thay cho socket thuần/OpenSSL tĩnh, khiến công cụ trên OpenSSL 3.5 có thể bỏ sót hoặc báo sai khi kiểm tra TLS 1.0/1.1 và cipher yếu trên `nginx-baseline` / `apache-baseline`.

### 1.3. Tại sao máy chủ Baseline và lệnh `openssl s_client` cần `@SECLEVEL=0`?

- **Phía máy chủ Baseline (`nginx-baseline:8443`, `apache-baseline:8444`):** Trên các container Nginx/Apache build với OpenSSL 3.x, nếu chỉ viết `ssl_protocols TLSv1 TLSv1.1 TLSv1.2;` hoặc `SSLProtocol all` thì OpenSSL 3.x vẫn chặn âm thầm ở tầng thư viện và từ chối handshake TLS 1.0/1.1 hoặc CBC/static RSA. Do đó, lab baseline nạp tệp `OPENSSL_CONF` riêng (`implement/nginx/openssl-legacy.cnf` và `implement/apache/openssl-legacy.cnf`) cùng chỉ thị `ssl_conf_command MinProtocol None` / `SSLOpenSSLConfCmd` đặt `MinProtocol = None` và `CipherString = DEFAULT:@SECLEVEL=0` để tái hiện chính xác trạng thái máy chủ cấu hình yếu kế thừa (legacy). Lưu ý: OpenSSL 3.x ở Debian/Ubuntu hiện đại thường không biên dịch SSLv2/SSLv3 vào thư viện, nên trọng tâm tái lập thực tế của lab nằm ở TLS 1.0/1.1, static RSA, CBC, missing HSTS, banner và nén HTTP (`BREACH`).
- **Phía máy kiểm thử khi chạy PoC thủ công:** Lệnh `openssl s_client` của Ubuntu 3.5 mặc định cũng chạy ở `@SECLEVEL=2`. Khi kiểm chứng hạ cấp TLS 1.0/1.1 hoặc bộ mã `AES128-SHA` (static RSA + CBC) trên baseline, **bắt buộc** dùng `OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf` hoặc thêm `-cipher 'DEFAULT:@SECLEVEL=0'` (`-cipher 'AES128-SHA:@SECLEVEL=0'`), nếu không chính `openssl s_client` sẽ tự báo lỗi `no protocols available` / `wrong cipher` trước khi kết nối tới server!

---

## 2. Bộ lệnh `testssl.sh` Chuẩn cho Lab và Thao tác Bảo vệ

> [!WARNING]
> **Cảnh báo cú pháp `testssl.sh` (tránh lỗi trực tiếp khi demo):**
> 1. **`testssl.sh` KHÔNG tồn tại cờ `--sni` hay `--servername`** (đó là cờ của `openssl s_client`). Muốn tách địa chỉ IP kết nối khỏi tên miền trong SNI/SAN, dùng **`--ip=<target_ip> https://localhost:<port>`**.
> 2. **Phân biệt `-h`, `-H` và `-B`:** Khi chạy đơn lẻ không có URI (`testssl.sh -h`), `-h` in menu trợ giúp; khi đi kèm URI mục tiêu, `-h` hoặc **`-H`** (`--header`/`--headers`) đều dùng để kiểm tra HTTP response headers (HSTS, cookies, `Server` banner). Ngược lại, kiểm tra **Heartbleed** dùng **`-B`** hoặc **`--heartbleed`** (tuyệt đối không nhầm `-H` là Heartbleed). Khuyến nghị dùng tên cờ đầy đủ khi cần kiểm tra từng CVE đơn lẻ.
> 3. **Cảnh báo SAN `DNS:localhost,IP:127.0.0.1`:** Vì chứng chỉ lab trong `../implement/certs/gen-certs.sh` chỉ cấp cho `localhost` và `127.0.0.1`, nếu chạy từ container khác bằng tên dịch vụ Docker (như `https://nginx-baseline:443`) sẽ bị cảnh báo sai tên miền trừ khi đi qua `--ip=<container_ip> https://localhost:443`. Từ máy WSL 2 host, quét trực tiếp `https://localhost:<port>`.

### 2.1. Bảng mục tiêu và ý nghĩa các cờ sử dụng

| Cờ `testssl.sh` | Tên đầy đủ | Tác dụng trong đồ án |
|---|---|---|
| `-p` | `--protocols` | Kiểm tra SSLv2, SSLv3, TLS 1.0, TLS 1.1, TLS 1.2, TLS 1.3 |
| `-S` | `--server-defaults` | Xem thông số mặc định: Extensions, Extended Master Secret, ALPN, Session Ticket, OCSP, thông tin chứng chỉ |
| `-P` | `--server-preference` | Kiểm tra máy chủ có ép thứ tự cipher (`ssl_prefer_server_ciphers` / `SSLHonorCipherOrder`) hay theo ý client |
| `-E` | `--cipher-per-proto` | Liệt kê toàn bộ bộ mã được chấp nhận theo từng phiên bản TLS (bắt `TLS_RSA_*`, `CBC`, `3DES`, `RC4`) |
| `-U` | `--vulnerable` | Chạy nhóm kiểm tra lỗ hổng TLS/HTTP (`Heartbleed`, `CCS`, `Ticketbleed`, `ROBOT`, `Renegotiation`, `CRIME`, `BREACH`, `POODLE`, `TLS_FALLBACK_SCSV`, `SWEET32`, `FREAK`, `DROWN`, `Logjam`, `BEAST`, `Lucky13`, `RC4`) |
| `-h` / `-H` | `--header` | Kiểm tra `Strict-Transport-Security` (HSTS), cờ cookie (`Secure`/`HttpOnly`/`SameSite`), `Server` banner (`-h` chạy không có URI sẽ in trợ giúp) |
| `--add-ca <file>` | — | Nạp Root CA nội bộ (`../implement/certs/out/ca.crt`) để đánh giá chính xác chuỗi tin cậy và SAN |
| `--ip=<ip>` | — | Kết nối tới IP chỉ định nhưng giữ nguyên hostname trong URI cho SNI và kiểm tra SAN |
| `-oA <basename>` | `--outFile` | Xuất đồng thời 4 định dạng bằng chứng: `.log`, `.csv`, `.html` và **pretty JSON** (`.json`); nếu muốn flat JSON array dùng `-oa` (`--outfile`) hoặc `-oj` (`--jsonfile`) |
| `--assume-http` | — | Ép `testssl.sh` 3.2+ chạy kiểm tra HTTP headers ngay cả khi banner/service chưa tự nhận diện |

### 2.2. Kịch bản lệnh quét toàn diện (Lập báo cáo)

Khuyến nghị chạy thông qua script chuẩn hóa `../implement/scripts/run-testssl.sh --full` (tự động dùng `testssl.sh` trên máy hoặc fallback sang container `drwetter/testssl.sh:3.2`, xuất hậu tố `-{fast|full}`, ví dụ `nginx-baseline-full.{json,html,csv,log}`) hoặc chạy tay từng mục tiêu vào `../implement/pentest-results/raw/` như dưới đây (xuất `<target>.{json,html,csv,log}`):

```bash
mkdir -p ../implement/pentest-results/raw

# 1. Nginx Baseline (:8443)
testssl.sh -p -S -P -E -U -h \
  --add-ca ../implement/certs/out/ca.crt \
  -oA ../implement/pentest-results/raw/nginx-baseline \
  https://localhost:8443

# 2. Apache Baseline (:8444)
testssl.sh -p -S -P -E -U -h \
  --add-ca ../implement/certs/out/ca.crt \
  -oA ../implement/pentest-results/raw/apache-baseline \
  https://localhost:8444

# 3. Nginx Hardened (:9443)
testssl.sh -p -S -P -E -U -h \
  --add-ca ../implement/certs/out/ca.crt \
  -oA ../implement/pentest-results/raw/nginx-hardened \
  https://localhost:9443

# 4. Apache Hardened (:9444)
testssl.sh -p -S -P -E -U -h \
  --add-ca ../implement/certs/out/ca.crt \
  -oA ../implement/pentest-results/raw/apache-hardened \
  https://localhost:9444
```

**Ví dụ tách IP và SNI đúng cú pháp (khi test qua container IP hoặc loopback rõ ràng):**

```bash
testssl.sh -p -S -h --ip=127.0.0.1 \
  --add-ca ../implement/certs/out/ca.crt \
  https://localhost:9443
```

### 2.3. Kịch bản Demo nhanh (~30 giây) khi Bảo vệ trước Hội đồng

Phiên quét `-E` đầy đủ mất nhiều phút cho 4 cổng. Khi bảo vệ trực tiếp, **mở sẵn tệp `.html` đã xuất từ `-oA`** để đối chiếu toàn bộ ma trận, sau đó chỉ chạy 1 lệnh quét nhanh (`-p -P -U -h`, bỏ `-E`) trên 1 cặp đối chứng:

```bash
# Hoặc chạy: ../implement/scripts/run-testssl.sh --fast
testssl.sh --quiet -p -P -U -h --add-ca ../implement/certs/out/ca.crt https://localhost:8443
testssl.sh --quiet -p -P -U -h --add-ca ../implement/certs/out/ca.crt https://localhost:9443
```

### 2.4. Trích xuất số liệu JSON chính xác để điền vào Báo cáo

Tuyệt đối không đếm tay hoặc đoán số lượng lỗi; dùng `jq` lọc từ tệp `.json` do `-oA` (`--outFile`, cấu trúc **pretty JSON** bọc trong `scanResult`) hoặc `-oa`/`-oj` (flat JSON array) sinh ra:

```bash
# Ví dụ với tệp xuất từ run-testssl.sh --full (nếu chạy -oA tay ở mục 2.2 thì thay bằng nginx-baseline.json)
# 1. Đếm số phát hiện theo severity (CRITICAL / HIGH / MEDIUM / LOW / WARN / INFO / OK) trên pretty JSON (-oA)
jq -r '[.. | objects | select(has("severity") and has("id"))] | group_by(.severity) | map({severity: .[0].severity, count: length}) | .[] | "\(.severity): \(.count)"' \
  ../implement/pentest-results/raw/nginx-baseline-full.json

# 2. Liệt kê chi tiết các mục cần đưa vào báo cáo (bỏ OK và INFO) trên pretty JSON (-oA)
jq -r '[.. | objects | select(has("severity") and has("id")) | select(.severity != "OK" and .severity != "INFO")] | .[] | "[\(.severity)] \(.id): \(.finding)"' \
  ../implement/pentest-results/raw/nginx-baseline-full.json

# (Ghi chú: nếu dùng -oa / -oj tạo flat JSON array thì có thể truy vấn ngắn gọn bằng '.[] | select(...)')
```

---

## 3. Bảng tra cứu Lỗ hổng TLS & Sàng lọc Dương tính giả (Cheat Sheet)

Bảng này tóm tắt chính xác cơ chế mật mã, phạm vi phiên bản, cách `testssl.sh` kiểm tra và quy trình Triage (tránh nhầm lẫn giữa các biến thể và tránh đánh giá sai dương tính giả).

| Tên kiểm tra (`testssl.sh`) | CVE / RFC | Cơ chế gốc rễ và điều kiện xảy ra (Chính xác kỹ thuật) | Sàng lọc dương tính giả (Triage) & Khắc phục |
|---|---|---|---|
| **Heartbleed**<br>(`--heartbleed` / `-B`) | CVE-2014-0160<br>RFC 6520 | Lỗi rò rỉ bộ nhớ OpenSSL `1.0.1`–`1.0.1f` (và `1.0.2-beta1`): không kiểm tra độ dài khai báo (`payload_length`) trong gói TLS Heartbeat so với kích thước thực, cho phép `memcpy` đọc tràn tới 64 KB RAM/lần (lộ khóa riêng, cookie, mật khẩu). | Kiểm tra phiên bản thư viện OpenSSL; nâng cấp bản vá, thu hồi và cấp lại toàn bộ cặp khóa/chứng chỉ nếu từng phơi bày. |
| **CCS Injection**<br>(`--ccs` / `-I`) | CVE-2014-0224 | Lỗi máy trạng thái OpenSSL (`< 1.0.1h`, `1.0.0m`, `0.9.8za`): cho phép MitM chèn sớm bản tin `ChangeCipherSpec` trước khi tính `master_secret`, ép hai bên chuyển sang trạng thái mã hóa với khóa rỗng/suy đoán được để giải mã và sửa đổi dữ liệu. | Không có false positive phổ biến; vá OpenSSL lên bản mới (OpenSSL 3.x miễn nhiễm). |
| **Ticketbleed**<br>(`--ticketbleed`) | CVE-2016-9244 | Lỗi triển khai trên một số thiết bị F5 BIG-IP: khi client gửi Session Ticket nhưng `Session ID` ngắn hơn 32 byte, server trả về đủ 32 byte khiến tối đa 31 byte bộ nhớ tiến trình chưa khởi tạo bị rò rỉ mỗi lần bắt tay. | Chỉ ảnh hưởng các appliance bị lỗi firmware; Nginx/Apache chuẩn dùng OpenSSL không dính. |
| **ROBOT** / Bleichenbacher<br>(`--robot`) | CVE-2017-17382 (và họ CVE 2017)<br>RFC 10015 | Tấn công oracle đệm RSA nhắm vào **trao đổi khóa tĩnh RSA (`TLS_RSA_*`)** trong TLS `<= 1.2`. **Điểm mấu chốt:** Khác với OAEP, `TLS_RSA_*` dùng đệm **RSAES-PKCS1-v1_5** (`0x00 0x02 ...`); nếu server phản hồi khác biệt (alert/timing/ngắt kết nối) khi bản mã giải ra sai chuẩn PKCS#1 v1.5, kẻ tấn công giải mã được `pre_master_secret` hoặc giả mạo chữ ký RSA mà không cần khóa riêng. | Tắt hoàn toàn các bộ mã bắt đầu bằng `TLS_RSA_*` (không PFS, vi phạm RFC 10015); chỉ dùng `ECDHE`. |
| **POODLE (SSLv3)** vs **TLS POODLE**<br>(`--poodle` / `-O`) | CVE-2014-3566 (SSLv3)<br>CVE-2014-8730 (TLS) | **1. SSL 3.0 POODLE:** Đặc tả SSL 3.0 chỉ kiểm tra byte cuối của padding CBC mà bỏ qua nội dung các byte padding trước đó → tạo **oracle tất định xác suất 1/256** (không phải lỗi timing).<br>**2. TLS POODLE:** Lỗi cài đặt ở một số server TLS 1.0–1.2 quên kiểm tra đầy đủ các byte padding CBC. | Tắt triệt để SSL 3.0 (RFC 7568) và bỏ CBC trên TLS 1.2; tránh nhầm lẫn SSL 3.0 POODLE (tất định) với Lucky 13 (timing). |
| **Lucky 13** & **Encrypt-then-MAC**<br>(`--lucky13`) | CVE-2013-0169<br>RFC 7366 | Kênh kề **thời gian (micro-giây)** đối với chế độ **MAC-then-Encrypt** (CBC cũ trên TLS 1.0–1.2): bước kiểm tra HMAC xử lý số khối khác nhau tùy độ dài padding, làm lộ thông tin bản rõ qua độ trễ phản hồi. | `Encrypt-then-MAC` (RFC 7366) giảm thiểu cho TLS 1.2 CBC, nhưng giải pháp chuẩn là tắt mọi cipher `*_CBC_*`, chỉ giữ **AEAD** (`AES-GCM`, `ChaCha20-Poly1305`). |
| **BEAST**<br>(`--beast`) | CVE-2011-3389 | Chỉ ảnh hưởng **CBC trên SSL 3.0 và TLS 1.0**: IV của record kế tiếp lấy trực tiếp từ khối ciphertext cuối của record trước (dễ đoán), cho phép script độc hại trong trình duyệt thực hiện tấn công chosen-plaintext dò cookie. **TLS 1.1 và TLS 1.2 CBC dùng IV ngẫu nhiên tường minh cho mỗi record nên KHÔNG bị BEAST.** | **Triage:** `testssl.sh` đánh cờ dựa trên việc *server còn mở TLS 1.0 + CBC*, trong khi trình duyệt hiện đại đã tự tách bản ghi `1/(n-1)`. Vẫn phải tắt TLS 1.0/1.1 để đạt chuẩn RFC 8996/9325. |
| **CRIME** vs **BREACH**<br>(`--compression` / `-C`,<br>`--breach` / `-T`) | CRIME: CVE-2012-4929<br>BREACH: CVE-2013-3587 | **CRIME** khai thác **nén ở tầng TLS** (đã loại bỏ trong TLS 1.3 và OpenSSL hiện đại). **BREACH** khai thác **nén HTTP (`gzip`/`deflate`)** ở tầng ứng dụng nên **vẫn xuất hiện ngay cả khi web dùng TLS 1.3 + cipher mạnh nhất!** | **Triage BREACH:** `testssl.sh` chỉ kiểm tra `Content-Encoding: gzip/deflate`. Chỉ có rủi ro thực khi trang bị nén **vừa chứa bí mật ổn định** (CSRF/session token) **vừa phản xạ input từ attacker**. Trang tĩnh công khai là cảnh báo nhẹ (`Info`). Khắc phục trên tuyến nhạy cảm bằng `gzip off;` / `SetEnv no-gzip 1`. |
| **SWEET32**<br>(`--sweet32`) | CVE-2016-2183 | Tấn công va chạm nghịch lý ngày sinh đối với **block cipher khối 64-bit** (`3DES`, `RC2`, `Blowfish`, `IDEA`) trong chế độ CBC: sau $2^{32}$ khối (~32 GB dữ liệu dưới cùng 1 khóa), xác suất va chạm tăng vọt làm lộ XOR hai khối bản rõ (dễ lộ cookie cố định). | **Triage:** Khó khai thác nếu phiên ngắn/ít dữ liệu và trình duyệt hiện đại không ưu tiên `3DES`, nhưng bắt buộc xóa `3DES` khỏi `ssl_ciphers`/`SSLCipherSuite`. |
| **RC4**<br>(`--rc4` / `-4`) | RFC 7465 | Stream cipher RC4 có độ thiên lệch thống kê mạnh trong keystream (Bar Mitzvah / RC4 NOMORE), cho phép khôi phục các byte cố định như cookie sau lượng lớn kết nối lặp lại. | Không chấp nhận dưới mọi hình thức; loại bỏ khỏi danh sách cipher (`!RC4`). |
| **DROWN**<br>(`--drown`) | CVE-2016-0800 | Tấn công **chéo giao thức**: nếu một dịch vụ khác (hoặc chính máy chủ web) bật **SSLv2** và **dùng chung khóa riêng RSA** với máy chủ TLS 1.2 hiện đại, kẻ tấn công dùng oracle SSLv2 để giải mã các phiên TLS 1.2 `TLS_RSA_*`. | Tắt SSLv2 trên mọi cổng/dịch vụ dùng chung chứng chỉ, và cấm `TLS_RSA_*`. |
| **FREAK** & **Logjam**<br>(`--freak`, `--logjam`) | FREAK: CVE-2015-0204<br>Logjam: CVE-2015-4000 | **FREAK:** Cho phép ép hạ cấp xuống `RSA_EXPORT` 512-bit (phá nhanh bằng tính toán hiện đại).<br>**Logjam:** Cho phép hạ cấp xuống `DHE_EXPORT` 512-bit hoặc tấn công các tham số nguyên tố DH `< 2048` bit phổ biến (ví dụ 1024-bit đã bị tính toán trước bằng sàng trường số). | Cấm `!EXPORT`; ưu tiên **ECDHE** (X25519 / P-256) theo RFC 10015; nếu dùng DHE phải từ 2048 bit trở lên (nhóm cố định RFC 7919). |
| **Secure Renegotiation**<br>(`--renegotiation` / `-R`) | CVE-2009-3555<br>RFC 5746 | Thiếu phần mở rộng `renegotiation_info` (hoặc `TLS_EMPTY_RENEGOTIATION_INFO_SCSV`) cho phép kẻ tấn công chèn tiền tố HTTP vào luồng dữ liệu trước khi bắt tay lại. Ngoài ra, cho phép client tự ý kích hoạt renegotiation liên tục gây **tấn công DoS CPU**. | Bảo đảm hỗ trợ RFC 5746 (`Secure Renegotiation: supported`) và tắt client-initiated renegotiation ở TLS 1.2. TLS 1.3 đã xóa bỏ hẳn Renegotiation, thay bằng `KeyUpdate`. |
| **Extended Master Secret** & **Fallback SCSV**<br>(`-S`, `--fallback`) | RFC 7627 (EMS)<br>RFC 7507 (SCSV) | **EMS:** Ràng buộc `master_secret` TLS 1.2 với `session_hash` của toàn bộ bắt tay, chống tấn công Triple Handshake (3SHAKE).<br>**`TLS_FALLBACK_SCSV`:** Cho phép server phát hiện client đang bị ép hạ cấp phiên bản và từ chối bằng `inappropriate_fallback`. (TLS 1.3 tích hợp sẵn sentinel `"DOWNGRD\x01"` / `"DOWNGRD\x00"` trong 8 byte cuối `ServerHello.random`). | Kiểm tra ở mục Server Defaults (`-S`) và `-U`; nếu chỉ bật TLS 1.2 & 1.3 không còn TLS cũ để hạ cấp thì rủi ro hạ cấp giảm tối đa. |
| **TLS 1.3 `0-RTT` Early Data** & **Replay**<br>(`-S`) | RFC 8446 §2.3 & §4.5<br>RFC 8470 | Gói 0-RTT mã hóa bằng `client_early_traffic_secret` (từ PSK cũ), chưa có PFS với `key_share` mới của server và **dễ bị Replay Attack** với các request thay đổi trạng thái (`POST /login`, thanh toán). **Chi tiết giao thức chính xác:** Khi server chấp nhận `early_data` trong `{EncryptedExtensions}`, client chỉ gửi `EndOfEarlyData` **sau khi nhận `{Finished}` của server**, và `EndOfEarlyData` được mã hóa bằng **`Early Secret` (`client_early_traffic_secret`)**, không phải Handshake Key. | Trên máy chủ web nên đặt `ssl_early_data off;` (Nginx) hoặc chỉ cho phép phương thức idempotent và trả `HTTP 425 Too Early` cho request thay đổi trạng thái. |
| **HSTS & Cookies**<br>(`-h`) | RFC 6797 | Thiếu `Strict-Transport-Security` khiến truy cập HTTP ban đầu (`:8080`) có thể bị **SSL stripping**. Lưu ý: trình duyệt bỏ qua header HSTS nếu gửi qua HTTP thuần; chỉ có hiệu lực khi gửi qua HTTPS. Cookie phiên cần đủ cờ `Secure`, `HttpOnly`, `SameSite`. | Cấu hình `max-age=31536000; includeSubDomains` trên HTTPS Hardened; đặt `Secure; HttpOnly; SameSite=Lax` cho cookie phiên. |
| **Điểm mù `QUIC / HTTP/3`** | RFC 9001 / 9114 | `testssl.sh` chỉ kiểm tra TLS trên giao vận **TCP**; hoàn toàn không đánh giá được giao thức HTTP/3 chạy trên UDP/QUIC (như tham số ALPN `h3`, 0-RTT của QUIC hay cấu hình chứng chỉ cổng UDP `:443`). | Nêu rõ giới hạn phạm vi trong báo cáo và buổi bảo vệ; không kết luận "an toàn cho HTTP/3" từ kết quả `testssl.sh`. |

---

## 4. Hướng dẫn Xác minh Thủ công (Manual PoC Verification Guide)

Kết quả từ `testssl.sh` cần được kiểm chứng chéo bằng thao tác thủ công (đã tích hợp khung vào `../implement/scripts/verify-poc.sh`) để chứng minh khả năng tái lập thực tế:

### 4.1. Kiểm chứng hỗ trợ giao thức lỗi thời (`TLS-01`: TLS 1.0 / TLS 1.1)

```bash
# Baseline (:8443 / :8444) — nạp OPENSSL_CONF legacy trên Ubuntu OpenSSL 3.5 để không bị SECLEVEL=2 chặn từ phía client
OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:8443 -servername localhost -tls1 </dev/null
OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:8444 -servername localhost -tls1_1 </dev/null

# Hardened (:9443 / :9444) — kỳ vọng bắt tay thất bại (handshake failure / protocol version)
OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:9443 -servername localhost -tls1 </dev/null
```

### 4.2. Kiểm chứng Static RSA & CBC không PFS (`TLS-02`) vs TLS 1.2/1.3 AEAD

```bash
# Ép bộ mã TLS_RSA_WITH_AES_128_CBC_SHA (static RSA, không PFS) trên Baseline
OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:8443 -servername localhost -tls1_2 -cipher 'AES128-SHA:@SECLEVEL=0' </dev/null

# Kiểm chứng Hardened từ chối static RSA nhưng chấp nhận ECDHE+AEAD (TLS 1.2) và TLS 1.3
OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf openssl s_client -connect 127.0.0.1:9443 -servername localhost -tls1_2 -cipher 'AES128-SHA:@SECLEVEL=0' </dev/null
openssl s_client -connect 127.0.0.1:9443 -servername localhost -tls1_2 -cipher 'ECDHE-RSA-AES128-GCM-SHA256' </dev/null
openssl s_client -connect 127.0.0.1:9443 -servername localhost -tls1_3 </dev/null
```

*Cách đọc nhanh:* Tìm dòng `Protocol`, `Cipher` và `Server Temp Key` (khi dùng ECDHE sẽ hiện `Server Temp Key: X25519, 253 bits` hoặc `ECDH, prime256v1, 256 bits`; khi dùng static RSA dòng `Server Temp Key` biến mất).

### 4.3. Kiểm chứng chuỗi chứng chỉ, SAN và CA nội bộ (`TLS-04`)

```bash
# Xác minh chuỗi chứng chỉ bằng CA lab (kỳ vọng Verify return code: 0 (ok))
openssl s_client -connect localhost:9443 -servername localhost \
  -CAfile ../implement/certs/out/ca.crt -showcerts </dev/null

# Trích xuất trực tiếp danh sách SAN và thời hạn từ chứng chỉ máy chủ trả về
openssl s_client -connect localhost:9443 -servername localhost </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

### 4.4. Kiểm chứng HSTS, `Server` banner, Cookie và Nén HTTP (`TLS-03`, `TLS-04`, `TLS-05`)

```bash
# 1. Đối chiếu thiếu HSTS, thiếu cờ Secure/HttpOnly trên cookie & lộ banner ở Baseline vs Hardened
curl -k -i https://localhost:8443/login
curl --cacert ../implement/certs/out/ca.crt -i https://localhost:9443/login

# 2. Chứng minh HTTP thuần (:8080) truyền bản rõ (tài khoản mẫu tổng hợp trong app.py)
curl -i -X POST http://localhost:8080/login -d "student_id=student01&password=DemoPass%402026"

# 3. Kiểm tra điều kiện nén HTTP (BREACH Triage): tìm "Content-Encoding: gzip" + bí mật + phản xạ tham số
# Dùng -sS -D - -o /dev/null để chỉ in response header mà không làm nhiễu terminal bằng dữ liệu gzip nhị phân
curl -k -sS -D - -o /dev/null -H "Accept-Encoding: gzip, deflate" "https://localhost:8443/?course=SEC301"
curl --cacert ../implement/certs/out/ca.crt -sS -D - -o /dev/null -H "Accept-Encoding: gzip, deflate" "https://localhost:9443/?course=SEC301"
```

### 4.5. (Tùy chọn) Bắt gói tin minh họa Cleartext HTTP vs TLS 1.3 trên Loopback

```bash
# Cửa sổ 1: bắt lưu lượng loopback cổng 8080 (HTTP) và 9443 (TLS 1.3)
sudo tshark -i lo -f "tcp port 8080 or tcp port 9443" -Y "http or tls.handshake"

# Cửa sổ 2: gửi 1 request HTTP và 1 request HTTPS để quan sát rõ mật khẩu lộ trên :8080 vs chỉ thấy SNI trên :9443
```

---

## 5. Top 16 Câu hỏi Phản biện & Gợi ý Trả lời Chuẩn Điểm cao

1. **Tại sao nhóm chọn `testssl.sh` thay vì chỉ dùng `nmap --script ssl-enum-ciphers`, `SSLyze`, hay `openssl s_client`?**  
   *Trả lời:* `openssl s_client` chỉ kiểm tra từng kết nối đơn lẻ nên dùng cho PoC thủ công; `nmap ssl-enum-ciphers` mạnh về liệt kê cipher và chấm điểm sơ bộ nhưng không kiểm tra sâu các CVE triển khai như Heartbleed, CCS Injection, Ticketbleed, ROBOT hay HTTP headers/HSTS. `testssl.sh` là công cụ chuyên sâu chuẩn ngành: dùng thuần Bash sockets kết hợp OpenSSL tĩnh đi kèm để tránh bị thư viện OpenSSL mới của hệ điều hành che khuất lỗi cũ, quét toàn diện từ giao thức, cipher preference, extensions đến CVE và security headers, đồng thời xuất JSON/HTML phục vụ kiểm chứng tái lập.

2. **Trong bản thiết kế Web Security có HAProxy ở cổng `:443`, tại sao khi Pentest nhóm lại quét trực tiếp 4 cổng của Nginx và Apache?**  
   *Trả lời:* HAProxy trong `System-Design.md` chạy L4 TCP pass-through theo chế độ **round-robin** giữa Nginx và Apache. Một lần chạy `testssl.sh` mở hàng trăm kết nối TCP độc lập; nếu quét thẳng vào `:443`, các gói thăm dò sẽ bị chia lẫn lộn sang cả Nginx lẫn Apache, làm sai lệch hoàn toàn cipher order, TLS extensions, chứng chỉ và kết quả CVE. Tách trực tiếp `nginx-baseline:8443`, `apache-baseline:8444`, `nginx-hardened:9443`, `apache-hardened:9444` giúp đánh giá chính xác từng máy chủ web như đúng tên đề tài.

3. **Ubuntu 26.04 / OpenSSL 3.5 mặc định đã rất an toàn, việc nhóm đặt `@SECLEVEL=0` ở Baseline có phải "tự tạo lỗi giả" không?**  
   *Trả lời:* Không. Mục tiêu của đồ án Pentest là đánh giá **năng lực phát hiện, xác minh PoC và khắc phục sai cấu hình TLS** trên cả Nginx và Apache. Trên các distro mới chạy OpenSSL 3.x, mặc định hệ thống đã tắt sẵn TLS 1.0/1.1 và cipher yếu, khiến mọi máy chủ quét lên đều giống nhau. Thiết lập Baseline bằng `@SECLEVEL=0` mô phỏng chính xác một máy chủ web kế thừa (legacy production/proxy cấu hình sai) còn giữ khả năng tương thích ngược nguy hiểm, từ đó làm rõ sự khác biệt trước–sau khi Hardening.

4. **Làm sao bảo đảm bản thân máy quét trên Ubuntu OpenSSL 3.5 không bị mù trước các giao thức cũ trên Baseline?**  
   *Trả lời:* `testssl.sh` tự xây dựng gói `ClientHello` ở mức byte bằng Bash sockets thuần và đi kèm bản OpenSSL tĩnh hỗ trợ giao thức cũ trong `./bin/` (chỉ cần không truyền `--ssl-native`). Khi xác minh PoC thủ công bằng `openssl s_client` hệ thống, nhóm truyền tường minh `OPENSSL_CONF=../implement/nginx/openssl-legacy.cnf` hoặc `-cipher 'DEFAULT:@SECLEVEL=0'` để mở khóa phía client.

5. **Tại sao lệnh quét của nhóm không dùng `--sni` hay `--servername`, và nếu mục tiêu không phân giải DNS thì truyền SNI thế nào?**  
   *Trả lời:* `--servername` là cờ của `openssl s_client`, còn `--sni` không tồn tại trong `testssl.sh`—truyền vào sẽ lỗi ngay. Trong `testssl.sh`, tên miền SNI luôn lấy từ phần host của URI mục tiêu, còn nếu muốn ép kết nối tới một IP cụ thể (ví dụ `127.0.0.1` hoặc IP container Docker) thì dùng cờ **`--ip=<target_ip> https://localhost:<port>`**.

6. **Tại sao máy chủ bật TLS 1.3 mạnh nhất vẫn bị `testssl.sh` cảnh báo `BREACH`? Lỗi này có luôn nghiêm trọng không?**  
   *Trả lời:* `BREACH` (CVE-2013-3587) khai thác **nén HTTP (`gzip`/`deflate`)** ở tầng ứng dụng phía trên TLS, không phụ thuộc phiên bản TLS hay cipher, nên TLS 1.3 vẫn có thể bị cảnh báo. Tuy nhiên, đây là mục dễ gây **dương tính giả**: `testssl.sh` chỉ kiểm tra sự hiện diện của `Content-Encoding: gzip`, trong khi khai thác thực tế cần trang đó vừa nén, vừa chứa bí mật cố định (CSRF token), vừa phản xạ đầu vào do kẻ tấn công tiêm vào. Nhóm dùng `curl` kiểm tra từng endpoint (như `/timetable`) để triage chính xác trước khi chốt mức `Low`/`Info` hoặc tắt `gzip`/`mod_deflate`.

7. **Khi `testssl.sh` báo `BEAST` hoặc `SWEET32`, nhóm đánh giá mức độ nghiêm trọng thực tế như thế nào?**  
   *Trả lời:* Nhóm không sao chép mù quáng nhãn cảnh báo mà thực hiện Triage: với **BEAST** (chỉ xảy ra trên SSL 3.0 / TLS 1.0 CBC, không xảy ra trên TLS 1.1/1.2 CBC vì dùng IV ngẫu nhiên từng gói), các trình duyệt hiện đại đã tự tách record `1/(n-1)` phía client, nên rủi ro thực tế là `Medium` thuộc nhóm tương thích cũ chứ không phải giải mã tức thời; với **SWEET32** (`3DES` 64-bit block), cần truyền tới ngưỡng va chạm $2^{32}$ khối (~32 GB) trên cùng một phiên kết nối. Tuy vậy, trong cấu hình Hardened vẫn loại bỏ triệt để TLS 1.0 và `3DES` theo RFC 8996 / RFC 9325.

8. **Tại sao chứng chỉ lab tự ký báo `Chain of trust: NOT ok` và thiếu `OCSP stapling`? Làm sao tách lỗi giả của lab với lỗi thật?**  
   *Trả lời:* Hệ thống trust store mặc định của Linux chỉ chứa các Root CA công cộng, không có Root CA nội bộ của nhóm, và lab cục bộ không chạy dịch vụ OCSP responder công cộng. Để kiểm tra đúng chuỗi chứng chỉ và SAN, mọi lượt quét chuẩn đều phải gắn `--add-ca ../implement/certs/out/ca.crt` (và dùng `-CAfile` khi chạy `openssl s_client`). Khi có `--add-ca`, nếu vẫn lỗi mới là lỗi cấu hình thật (thiếu `fullchain.pem`, hết hạn, hoặc sai SAN).

9. **Nếu đã bật TLS 1.3 thì tại sao vẫn phải sửa cấu hình TLS 1.2? TLS 1.3 có tự bảo vệ kết nối TLS 1.2 không?**  
   *Trả lời:* Không hoàn toàn. Kết nối TLS 1.3 miễn nhiễm với static RSA hay CBC, nhưng nếu máy chủ vẫn bật các bộ mã TLS 1.2 yếu (như `TLS_RSA_*` hoặc CBC), kẻ tấn công vẫn có thể ép các client cũ (hoặc không có cơ chế chống hạ cấp hoàn hảo) dùng TLS 1.2 yếu, hoặc khai thác các oracle như ROBOT/Bleichenbacher trên chính khóa riêng RSA dùng chung của máy chủ đó. Do đó, cấu hình Hardened phải khóa chặt cả TLS 1.2 chỉ còn `ECDHE` + `AEAD` (theo RFC 9325 & RFC 10015).

10. **Tại sao chứng chỉ RSA 2048-bit vẫn đạt được Perfect Forward Secrecy (PFS), trong khi bộ mã `TLS_RSA_*` lại mất PFS và dính ROBOT?**  
    *Trả lời:* Cần phân biệt **thuật toán chứng chỉ dùng để KÝ** với **thuật toán TRAO ĐỔI KHÓA**: trong `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256`, khóa RSA trên chứng chỉ *chỉ dùng để ký xác thực* lên tham số `ECDHE` tạm thời (khóa phiên nằm ở cặp khóa ECDHE sinh mới mỗi phiên rồi xóa ngay → đạt PFS). Ngược lại, trong `TLS_RSA_WITH_AES_128_CBC_SHA`, client dùng khóa công khai RSA của server để *mã hóa trực tiếp `pre_master_secret`* bằng đệm PKCS#1 v1.5 → ai trộm được Private Key về sau sẽ giải mã được toàn bộ lưu lượng quá khứ (mất PFS) và mở đường cho oracle ROBOT.

11. **Cấu trúc Cipher Suite trong TLS 1.2 khác TLS 1.3 ở điểm nào, và khi đánh giá TLS 1.3 cần kiểm tra thêm gì ngoài 5 tên cipher?**  
    *Trả lời:* Trong TLS 1.2, tên cipher suite gộp cả 4 yếu tố (`KeyExchange_Auth_BulkCipher_Hash`). Sang TLS 1.3 (RFC 8446 / 9846), 5 tên cipher suite chuẩn chỉ quy định **AEAD + hàm băm HKDF** (ví dụ `TLS_AES_128_GCM_SHA256`), còn trao đổi khóa (`ECDHE` bắt buộc PFS) và thuật toán chữ ký tách riêng sang các extension `supported_groups`/`key_share` và `signature_algorithms`. Vì vậy khi kiểm tra TLS 1.3 bằng `testssl.sh -S`, nhóm phải kiểm tra thêm nhóm đường cong (`X25519`, `P-256`), chính sách `0-RTT Early Data` (`ssl_early_data off` để tránh replay) và Session Ticket/rotation.

12. **Công cụ `testssl.sh` có những giới hạn hay điểm mù nào cần lưu ý khi đánh giá web server hiện đại?**  
    *Trả lời:* Thứ nhất, `testssl.sh` chỉ chạy trên **TCP**, không kiểm tra được **HTTP/3 (QUIC/UDP)** hay 0-RTT của QUIC. Thứ hai, các kiểm tra như `BREACH`, `BEAST`, `SWEET32`, hay `Lucky 13` (mang tính thăm dò cấu hình) dễ tạo cảnh báo hình thức nếu không kết hợp `curl`/`openssl` triage điều kiện ứng dụng. Thứ ba, `testssl.sh` đánh giá tầng truyền tải và security headers chứ không thay thế kiểm thử logic ứng dụng (xác thực người dùng, phân quyền BOLA/IDOR, hay bảo mật kết nối nội bộ phía sau reverse proxy).

13. **Trong nhật ký `testssl.sh` và `openssl` trên cụm Portal xuất hiện `X25519MLKEM768` (`FS_KEMs`), còn `60-db-mtls.log` ghi `KEMs offered: None`; đồng thời lúc thấy `ECDH 253` lúc thấy `ECDH 521` — giải thích thế nào?**  
    *Trả lời:* **OpenSSL 3.5** trên các container web mặc định ưu tiên cơ chế trao đổi khóa lai hậu lượng tử (Hybrid PQ/T KEM) **`X25519MLKEM768`** (kết hợp `X25519` truyền thống với `ML-KEM-768` chuẩn FIPS 203 / RFC 10024) cho TLS 1.3 (`10-nginx-full.log`, `50-apache-early-data.txt`). Ngược lại, PostgreSQL 18 trong `60-db-mtls.log` chỉ bật các đường cong ECDH cổ điển (`prime256v1`, `X25519`) theo mặc định `ssl_ecdh_curve` nên báo `KEMs offered: None`. Còn con số `ECDH 253` là độ dài entropy scalar thực của `X25519` (trường $2^{255}-19$ sau kẹp bit còn 253 bit), trong khi `ECDH 521` là đường cong NIST `secp521r1` (P-521) được chọn khi client ưu tiên ở cấu hình Baseline tắt `ssl_prefer_server_ciphers`.

14. **Nhóm đã tắt Session Ticket (`ssl_session_tickets off` / `SSLSessionTickets off`) để bảo vệ PFS, tại sao `testssl.sh` trên `nginx-hardened` vẫn báo `Session Resumption: Tickets no, ID: yes` trong khi cụm Portal báo `ID: no`?**  
    *Trả lời:* Có hai cơ chế khôi phục phiên khác nhau ở TLS 1.2: (1) **Session Ticket (stateless — RFC 5077)** dùng STEK tĩnh trên cụm server nên được tắt để tránh lộ khóa vé làm mất PFS; và (2) **Session ID (stateful)** lưu trạng thái trong RAM máy chủ theo thời hạn ngắn (`ssl_session_timeout`). `nginx-hardened` và `apache-hardened` giữ cache RAM cục bộ (`ssl_session_cache shared:SSL:10m` / `SSLSessionCache shmcb:...`) nên `ID: yes`, còn `implement/web/nginx.conf` không cấu hình `ssl_session_cache` (mỗi worker giữ riêng) và `implement/web/apache.conf` không nạp `mod_socache_shmcb` (`SSL Session ID support: no`) nên cụm Portal báo `ID: no` (và không đồng bộ ID giữa Nginx/Apache qua HAProxy).

15. **Tại sao cả `apache-baseline` lẫn `apache-hardened` đều trả về tiêu đề `Server: gunicorn` dù đã cấu hình `ServerTokens Prod` và `ServerSignature Off`?**  
    *Trả lời:* Khác với Nginx (`server_tokens off` ghi đè trực tiếp tiêu đề `Server` thành `nginx`), mô-đun `mod_proxy_http` của Apache mặc định **chuyển tiếp nguyên vẹn header `Server` từ backend upstream** (ở đây là `gunicorn` trong `portal`), còn `ServerTokens Prod` chỉ áp dụng cho các phản hồi do chính Apache tự sinh (như trang lỗi 403/404 nội bộ). Nếu muốn che hoàn toàn chuỗi `gunicorn` ở Apache, chỉ cần thêm `Header unset Server` hoặc `Header always set Server "Apache"` trong `<VirtualHost>` (kèm `mod_headers`).

16. **Tại sao `apache-baseline` xuất hiện `DHE-RSA-*` (`DH 2048` / `LOGJAM-common_primes`) còn `nginx-baseline` thì không, và `TLS_FALLBACK_SCSV` (`supported`) trên Baseline có ngăn được hạ cấp TLS 1.0/1.1 không?**  
    *Trả lời:* Trên OpenSSL `@SECLEVEL=0`, thư viện hỗ trợ sẵn các tham số nhóm FFDHE chuẩn (như `RFC 3526 Group 14 — 2048 bit`) nên Apache tự động bật các bộ mã `DHE-RSA-*` (`testssl.sh` ghi nhận nhóm phổ biến `INFO` nhưng xác nhận `LOGJAM: not vulnerable` vì không có `DH_EXPORT` 512-bit), còn Nginx không bật DHE nếu không khai báo `ssl_dhparam`. Về **`TLS_FALLBACK_SCSV` (RFC 7507)**, cơ chế này chỉ ngăn chặn việc ép hạ cấp đối với **trình khách có hỗ trợ SCSV** khi chủ động gửi lại ClientHello thấp hơn; nó **không** chặn được kẻ tấn công kết nối trực tiếp bằng TLS 1.0/1.1 hoặc trình khách cũ không gửi SCSV — do đó vẫn bắt buộc phải tắt hẳn TLS 1.0 và TLS 1.1 ở máy chủ.
