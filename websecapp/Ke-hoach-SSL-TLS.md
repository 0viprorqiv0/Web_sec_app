# Kế hoạch đề tài 10 — SSL/TLS và triển khai website HTTPS với chứng chỉ tự ký

**Trạng thái** · Đã có [lab chạy cục bộ](README.md) và [kế hoạch kiểm thử](TESTING.md). Bảng trước và sau chỉ điền khi có hai đợt đo tương ứng.

**Bản thảo** · [Report.md](../Docs/websecapp/Report.md) · [Bố cục 30 trang](../Docs/websecapp/layout.md) · [Sáu giai đoạn trong Bảng 6.1](../Docs/websecapp/Report.md#61-what-each-stage-can-establish)

## 1. Mục tiêu và sản phẩm bàn giao

Tình huống xuyên suốt là một sinh viên mở trang đăng nhập, gửi biểu mẫu rồi xem thời khóa biểu mẫu. Dùng một website để giải thích ba câu hỏi ở [mục 1.2](../Docs/websecapp/Report.md#12-project-objectives).

| Câu hỏi | Phép đối chiếu | Bằng chứng quyết định |
|---|---|---|
| Máy khách nhận biết đúng máy chủ bằng cách nào? | Giữ nguyên chứng chỉ, lần lượt thay đổi sự tin cậy và tên cần kiểm tra | Ba kết quả OpenSSL có lý do thành công hoặc thất bại riêng |
| Người quan sát đường truyền thấy gì? | Gửi cùng dữ liệu giả lập qua HTTP và HTTPS trên cùng chặng mạng | Hai đoạn lưu lượng có thời điểm, số khung tin và phản hồi tương ứng |
| Một phiên TLS 1.3 có phản ánh toàn bộ chính sách của máy chủ? | So sánh phiên đã thương lượng với khả năng máy chủ chấp nhận qua các lần kiểm tra | Bảng trước và sau, thay đổi cấu hình, kết quả truy cập hợp lệ |

**Sản phẩm cuối kỳ**

1. Website cục bộ khởi động bằng một lệnh sau khi chuẩn bị môi trường. Hai dịch vụ chạy thường trực là Nginx và Flask.
2. Hướng dẫn dựng lại lab, xác minh chứng chỉ, chạy kiểm thử ngoại tuyến, dừng dịch vụ và khôi phục cấu hình.
3. Hồ sơ thực nghiệm gồm kết quả gốc lưu riêng, danh mục SHA-256 và bản trích dẫn đã che dữ liệu nhạy cảm.
4. Báo cáo tiếng Anh hoàn chỉnh theo đề cương, bảng 8.1–8.4, hình 8.1–8.2 và kịch bản trình diễn 10 phút.

**Giới hạn** · Chỉ dùng máy cục bộ và dữ liệu giả. Email, VPN, API và mTLS là ví dụ lý thuyết ở chương 5. Không cần Apache, HAProxy, PostgreSQL, quản trị sinh viên, đăng ký học phần, chuyển đổi dự phòng hay giao diện chạy công cụ đánh giá.

## 2. Thiết kế lab

| Thành phần | Trách nhiệm | Điều kiện kiểm tra |
|---|---|---|
| Flask | Hiển thị biểu mẫu, xác thực tài khoản mẫu qua HTTPS, trả thời khóa biểu, đăng xuất | Truy cập trực tiếp thời khóa biểu khi chưa đăng nhập bị từ chối hoặc chuyển về đăng nhập |
| Nginx | Tiếp nhận HTTP đối chứng và HTTPS, kết thúc TLS, chuyển tiếp vào mạng nội bộ | Chỉ công bố cổng trên loopback. Không công bố cổng Flask |
| OpenSSL | Tạo và kiểm tra chứng chỉ máy chủ tự ký, xác minh tên và kết nối | Dấu vân tay chứng chỉ đang phục vụ khớp bản đã tạo |
| Wireshark | Quan sát chặng từ máy khách đến Nginx | Có đủ hai chiều của đúng kết nối và xác định được vị trí bắt gói |
| testssl.sh | Bổ sung thông tin về cấu hình TLS của chính website lab | Lưu phiên bản, phạm vi, thời điểm và tình trạng hoàn tất của từng phép đo |
| Docker Compose | Quản lý hai dịch vụ, mạng nội bộ và kiểm tra sẵn sàng | Dựng lại được trên môi trường sạch, không tự khởi chạy đánh giá |

### 2.1. Đường đi của dữ liệu

```mermaid
flowchart TB
    accTitle: HTTP and HTTPS Request Paths
    accDescr: Nginx forwards a stateless HTTP sample sign-in and terminates TLS for HTTPS. Only HTTPS supports sessions.

    browser["Web Browser"]
    subgraph openssl["OpenSSL Client"]
        connect["Initiate TLS Handshake"]
        verify["Verify Server Certificate"]
    end

    subgraph nginx["Nginx Reverse Proxy"]
        http["Restrict HTTP Requests"]
        tls["Terminate TLS"]
        proxy["Forward Requests"]
    end

    browser -->|"HTTP localhost:1001"| http
    browser -->|"HTTPS localhost:1000"| tls
    connect -.->|"TLS localhost:1000"| tls
    tls -.->|"Server certificate"| verify
    http -->|"Sample sign-in only"| proxy
    tls -->|"Sample and private sign-in"| proxy
    proxy -->|"Internal HTTP"| flask["Flask Application :8000"]
```

Đường liền biểu diễn yêu cầu web. Đường nét đứt biểu diễn quá trình OpenSSL kiểm tra chứng chỉ do Nginx cung cấp.

Hai cổng trên là đề xuất để tránh trùng với lab Pentest hiện có. Kiểm tra cổng trống trước khi chạy. Nếu đổi cổng, cập nhật tài liệu và giữ cổng mới cố định trong cả đợt đo. Cổng HTTP chỉ phục vụ đối chứng trong lúc thực hành. Đóng cổng này sau khi thu đủ dữ liệu.

**Ranh giới bảo vệ.** Trình duyệt xác minh chứng chỉ của Nginx. Nginx đọc được nội dung đã giải mã và chuyển tiếp qua HTTP trong mạng Docker riêng. Bắt gói ở chặng Flask sẽ trả lời một câu hỏi khác. Vị trí bắt gói phải xuất hiện ngay trong chú thích hình.

### 2.2. Tận dụng dự án Pentest

| Nguồn tham khảo | Tận dụng | Điều chỉnh cho đề tài 10 |
|---|---|---|
| [Giao diện](../pentest/app/templates/) và [tài nguyên](../pentest/app/static/) | Bố cục đăng nhập, bảng lịch, kiểu chữ | Bỏ phần chọn máy chủ, nhãn cấu hình Pentest và thành phần không phục vụ demo. Giữ thông tin giấy phép của tài nguyên dùng lại |
| [Luồng Flask](../pentest/app/app.py) | Đăng nhập, kiểm tra phiên, lịch mẫu và đăng xuất | Giữ CSRF và kiểm tra quyền ở máy chủ. Không cho phép header do máy khách chọn làm yếu chính sách cookie |
| [Cấu hình Nginx](../pentest/nginx/hardened.conf) | Cách phân tách Nginx và ứng dụng | Một máy chủ HTTPS, một chứng chỉ máy chủ tự ký trực tiếp, một cấu hình hoạt động tại mỗi thời điểm |
| [Cơ chế cấp chứng chỉ Pentest](../pentest/certs/gen-certs.sh) | Dùng để giải thích sự khác biệt trong chương 3 | Không lấy chuỗi CA trung gian, khóa hoặc dữ liệu đo của lab Pentest làm kết quả của đề tài 10 |

### 2.3. Cấu trúc triển khai

```text
websecapp/
  lab.py                   # Compose lifecycle and HTTPS readiness
  credentials.py           # Local certificate and demo key
  check_lab.py             # Explicit loopback integration checks
  compose.yaml             # HTTPS by default
  compose.compare.yaml     # Optional HTTP comparison
  app/
    Dockerfile
    requirements.txt
    portal/
      __init__.py
      routes.py
      templates/
      static/
  nginx/portal.conf
  tests/
    test_portal.py
    test_configuration.py
```

Khóa riêng và dữ liệu truy cập nằm trong `.runtime/` được Git bỏ qua. Nginx chỉ đọc thư mục TLS. Flask chỉ nhận dấu băm của khóa đăng nhập ngẫu nhiên. Xem [cách kiểm tra trước khi demo](TESTING.md).

## 3. Sáu giai đoạn thực nghiệm

### 3.1. Implementation — OpenSSL, Nginx và Flask

1. Ghi môi trường chạy, phiên bản Docker Compose, Nginx, Python, OpenSSL và vị trí trình duyệt. Xác định trước giao diện bắt gói nếu Docker chạy trong WSL.
2. Dựng trang đăng nhập, thời khóa biểu giả lập và thao tác đăng xuất. Với phiên HTTPS, dùng cookie Secure, HttpOnly, SameSite và kiểm tra CSRF. Không ghi nội dung biểu mẫu vào log.
3. Dùng cùng biểu mẫu đăng nhập mô phỏng tại `/demo/login` trên hai cổng. Hai ô chỉ chứa dữ liệu công khai, không nhập mật khẩu cá nhân. HTTP trả ngay lịch mẫu. HTTPS kiểm tra CSRF và cấp phiên chỉ cho lịch mẫu. Tách tài khoản có khóa riêng tại `/login` trên HTTPS.
4. Dùng OpenSSL tạo cặp khóa riêng của lab và chứng chỉ máy chủ tự ký trực tiếp. Đặt SAN duy nhất là `DNS:localhost` để giữ đúng giả thiết ở [Bảng 3.3](../Docs/websecapp/Report.md#33-self-signed-certificates-and-trust-models). Ghi thời hạn, mục đích sử dụng và dấu vân tay SHA-256. Không tự tạo lại khóa ở mỗi lần khởi động.
5. Kiểm tra cấu hình Compose và Nginx, chờ Flask sẵn sàng rồi kiểm tra phản hồi từ phía máy khách. Nếu thiếu khóa, khóa không khớp hoặc cổng bận, dừng và báo lỗi rõ ràng.

**Điều kiện chuyển bước** · Hai dịch vụ hoạt động, biểu mẫu đối chứng trả phản hồi trên cả hai đường truyền, cổng Flask không công bố ra máy chủ. Lưu sơ đồ và thông tin công khai cho Hình 7.1–7.2, Bảng 7.1–7.2.

### 3.2. Verification — OpenSSL

Đối chiếu dấu vân tay bản máy chủ trả về với bản gốc nhận từ bước tạo chứng chỉ. Dùng phạm vi tin cậy riêng cho máy khách thử nghiệm. Giữ nguyên máy chủ, cổng, SNI và chứng chỉ. Chỉ thay đổi yếu tố ghi trong bảng. Yêu cầu máy khách dừng khi xác minh lỗi.

| Mã | Tin cậy trực tiếp | Danh tính cần kiểm tra | Kỳ vọng | Cách diễn giải |
|---|---|---|---|---|
| V1 | Chưa | `localhost` | Từ chối | Máy khách chưa tin chứng chỉ tự ký |
| V2 | Có | `localhost` | Chấp nhận nếu các kiểm tra khác đạt | Chứng chỉ được tin và SAN khớp tên |
| V3 | Có | `127.0.0.1` | Từ chối | SAN chỉ có tên DNS, không có địa chỉ IP |

Ghi mã kết thúc, lý do xác minh, dấu vân tay và phiên bản TLS, bộ mã nếu có. Nếu V3 lỗi do không kết nối được, chưa thể kết luận về SAN. Với V2, kiểm tra riêng TLS 1.2 và 1.3 trong khả năng của máy khách. Không bỏ qua cảnh báo trình duyệt để tính là thành công.

**Điều kiện chuyển bước** · Giải thích được kết quả của từng ca, phân biệt lỗi tin cậy và lỗi tên. Điền kết quả thật vào Bảng 8.1, giữ nguyên cột kỳ vọng ở Bảng 3.3.

### 3.3. Traffic Analysis — Wireshark

1. Dùng hồ sơ trình duyệt riêng và cửa sổ thu ngắn. Chỉ thu lưu lượng lab ở phía máy khách, không nạp bí mật phiên. Kiểm tra chính sách tự chuyển sang HTTPS của trình duyệt trước khi diễn giải.
2. Bấm Sign In trên trang HTTP. Ghi thời điểm, số khung tin của POST chứa hai trường giả lập và phản hồi lịch mẫu. Nếu thiếu POST, kiểm tra giao diện thu và giao thức thực tế.
3. Bấm Sign In trên trang HTTPS với cùng hai giá trị. Đối chiếu thời điểm gửi, bản ghi TLS và lịch hiển thị. Phân biệt bảo mật đường truyền với chính sách phiên của từng trang.
4. Chọn hai bắt tay đầy đủ tương ứng TLS 1.2 và 1.3 nếu thu được. Đối chiếu ClientHello, ServerHello và phần còn quan sát được với Hình 4.1–4.2. Ghi rõ nếu có khôi phục phiên hoặc thiếu đầu kết nối.

**Đầu ra** · Hình 8.1 so sánh cùng một biểu mẫu ở hai đường truyền. Hình 8.2 chú thích số khung tin bắt tay. Giải thích vì sao OpenSSL là một bên tham gia kết nối còn Wireshark trong thí nghiệm này chỉ quan sát lưu lượng.

### 3.4. Security Assessment — testssl.sh

Chỉ đánh giá cấu hình của listener HTTPS cục bộ thuộc lab đã xác định. Không mở giao diện nhập mục tiêu, không khởi chạy công cụ tự động từ website. Nếu phạm vi, đích thực tế hoặc quyền thực hiện không rõ ràng, dừng bước này.

- Chốt bản cấu hình ban đầu, phiên bản công cụ, thời điểm và danh sách tiêu chí trước khi đọc kết quả.
- Lưu báo cáo gốc. Trích thông tin về phiên bản giao thức, bộ mã, danh tính chứng chỉ và phần kiểm tra chưa hoàn tất. Ghi riêng lỗi công cụ hoặc lỗi môi trường.
- Đối chiếu với V1–V3. Cảnh báo tự ký phải được giải thích theo mô hình tin cậy đã chọn. Không quy thành lỗi mã hóa hay lỗ hổng đã xác nhận chỉ vì có cảnh báo.

**Đầu ra** · Bảng 8.2 có cột tiêu chí, quan sát ban đầu, nguồn bằng chứng, trạng thái xác minh và giới hạn. Không sử dụng kết quả từ các cổng của dự án Pentest.

### 3.5. Hardening — Nginx

| Tiêu chí cần đối chiếu | Chính sách đích của lab | Kiểm tra sau thay đổi |
|---|---|---|
| Phiên bản | Ưu tiên TLS 1.3, giữ TLS 1.2 để so sánh, loại giao thức cũ | Ghi phiên bản thực tế của từng ca hợp lệ và đối chiếu báo cáo cấu hình |
| Bảo vệ bản ghi | Với TLS 1.2 ưu tiên ECDHE và AEAD. Đánh giá TLS 1.3 riêng | Đối chiếu từng nhóm bộ mã theo phiên bản |
| Dữ liệu sớm | Không sử dụng 0-RTT cho đăng nhập | Kiểm tra chính sách đang nạp và đăng nhập thông thường |
| Danh tính máy chủ | Giữ nguyên khóa, chứng chỉ và SAN trong đợt so sánh | Dấu vân tay và kết quả V1–V3 ổn định |
| Phạm vi truy cập | Loopback, ứng dụng nội bộ, HTTP chỉ mở trong phiên đối chứng | Xác nhận cổng công bố trước và sau demo |

Chỉ sửa sai lệch có căn cứ. Không bật giao thức yếu để tạo chênh lệch. Nếu cấu hình ban đầu đã đạt, ghi “đạt từ đầu” và kiểm tra lại tính lặp lại. Lưu chênh lệch cấu hình đã lược bí mật, kiểm tra cú pháp trước khi nạp lại. Nếu truy cập hợp lệ bị gián đoạn, khôi phục bản đã kiểm tra gần nhất và ghi nhận lần thay đổi thất bại.

**Đầu ra** · Bảng 8.3 nối từng quan sát với quyết định, lý do, tác động dự kiến và phương án khôi phục.

### 3.6. Evaluation — OpenSSL và testssl.sh

Lặp lại phép đo với cùng máy khách, tên, cổng, chứng chỉ, phiên bản công cụ và tiêu chí. Chỉ thay đổi chính sách Nginx đã ghi nhận. Nếu một biến khác thay đổi, giải thích ảnh hưởng hoặc đo lại để có cặp so sánh hợp lệ.

| Bảng 8.4 · Tiêu chí | Trước | Sau | Căn cứ cần dẫn |
|---|---|---|---|
| Tin cậy và khớp tên | Chưa đo | Chưa đo | V1–V3, dấu vân tay |
| TLS 1.2 và TLS 1.3 | Chưa đo | Chưa đo | Kết quả từng phiên và báo cáo cấu hình |
| Chính sách bộ mã | Chưa đo | Chưa đo | Hai báo cáo cùng phạm vi |
| Đăng nhập, lịch và đăng xuất | Chưa đo | Chưa đo | Kiểm thử phiên và truy cập sau đăng xuất |
| Kiểm tra bị gián đoạn | Chưa đo | Chưa đo | Nhật ký lỗi, thời điểm và ảnh hưởng |

**Nghiệm thu** · Mỗi kết luận có dẫn chứng. Đánh dấu *đạt*, *chưa đạt* hoặc *chưa đủ căn cứ* cho từng tiêu chí. Không kết luận ứng dụng an toàn toàn diện từ kết quả TLS. Không gọi một thay đổi là cải thiện nếu chưa có phép đo so sánh được.

## 4. Kiểm thử, bằng chứng và xử lý sự cố

### 4.1. Danh sách kiểm thử tối thiểu

| Mã | Tình huống | Kết quả cần đạt |
|---|---|---|
| APP-01 | Mở thời khóa biểu khi chưa đăng nhập hoặc sau đăng xuất | Không trả dữ liệu cá nhân |
| APP-02 | Gửi sai thông tin hoặc thiếu CSRF khi đăng nhập | Từ chối, không tạo phiên đăng nhập, phản hồi không lộ bí mật |
| APP-03 | Đăng nhập đúng, xem lịch, tải lại, đăng xuất | Phiên HTTPS hoạt động đúng, không còn quyền xem lịch sau đăng xuất |
| APP-04 | Dùng đường HTTP đối chứng | Chỉ nhận dữ liệu giả lập, không tạo phiên, không trả thông tin tài khoản |
| CFG-01 | Thiếu khóa, sai cặp khóa, chứng chỉ hết hạn hoặc cổng bận | Báo lỗi cụ thể, không thông báo sẵn sàng |
| CFG-02 | Khởi động lại khi cấu hình không đổi | Giữ nguyên dấu vân tay và không công bố thêm cổng |
| TLS-01 | Thực hiện V1–V3 và các phiên bản cho phép | Ghi riêng kết quả xác minh danh tính và kết quả thương lượng |
| OBS-01 | Thiếu khung tin đầu, nhầm giao diện mạng hoặc HTTP bị nâng cấp | Ghi nhận thiếu dữ liệu, không suy diễn từ ảnh chụp |
| REP-01 | Công cụ dừng giữa chừng hay thiếu báo cáo sau thay đổi | Không tính là đạt, ghi rõ phần nào chưa so sánh được |

Dùng pytest với Flask test client và dữ liệu giả cho kiểm thử ứng dụng. Mô phỏng thao tác ngoài tiến trình trong kiểm thử tự động. Tách buổi thực nghiệm có giám sát trên lab khỏi bộ test thường ngày. Giữ nguyên kiểm tra xác minh TLS khi xử lý sự cố.

### 4.2. Quy ước lưu bằng chứng

- Mỗi đợt có mã riêng theo thời gian UTC. Lưu tên người thực hiện, phạm vi, phiên bản công cụ, cấu hình, thời gian bắt đầu và kết thúc, kết quả, mã lỗi, đường dẫn và SHA-256 của từng tệp gốc.
- Phân nhóm theo `verification/`, `traffic/`, `before/`, `changes/`, `after/` và `redacted/`. Giữ bản gốc riêng, kiểm tra lại dấu băm sau khi chuyển. Chỉ dùng bản đã lược dữ liệu nhạy cảm trong báo cáo.
- Hạn chế quyền đọc cho nhóm phụ trách. Không đưa khóa riêng, mật khẩu, cookie phiên, nội dung bắt gói hoặc báo cáo công cụ thô lên Git. Dừng thu khi đủ dữ liệu. Không tự xóa bằng chứng khi chưa thống nhất thời hạn lưu.
- Khi ghi kết quả, dùng mẫu “mã phép thử — điều kiện — kỳ vọng — quan sát — bằng chứng — kết luận — giới hạn”. Mỗi hình thực nghiệm ghi mã lần đo và vị trí quan sát.

### 4.3. Rủi ro khi trình diễn

| Hiện tượng | Quyết định |
|---|---|
| Trình duyệt cảnh báo dù OpenSSL đã xác minh thành công | Kiểm tra phạm vi tin cậy của mỗi máy khách. Chỉ sử dụng hồ sơ lab hỗ trợ mô hình tin cậy đã chọn. Nếu không hỗ trợ, trình bày V2 bằng OpenSSL và ghi giới hạn |
| Không thấy lưu lượng khi dùng Windows và WSL | Xác định tiến trình chạy ở đâu, kiểm tra lại chặng phía máy khách bằng một yêu cầu vô hại. Không chuyển sang bắt toàn bộ lưu lượng máy |
| Phiên TLS 1.3 không hiển thị chứng chỉ trong Wireshark | Đối chiếu Hình 4.2 và kết quả OpenSSL. Không kết luận máy chủ thiếu chứng chỉ từ ảnh gói tin |
| Không có sai lệch giữa hai lần đo | Giải thích tính ổn định và giới hạn của phép đo, không tạo cấu hình yếu để có hình so sánh |
| Không đủ thời gian chạy lại công cụ khi bảo vệ | Mở bằng chứng đã thu trước, công bố thời điểm và phiên bản. Phân biệt dữ liệu lưu sẵn với thao tác trực tiếp |

## 5. Kế hoạch nhóm và tiến độ

Giả định nhóm bốn người, mười ngày làm việc. Có thể ghép vai trò nếu nhóm nhỏ hơn. Người phụ trách kết quả và người rà soát nên là hai thành viên khác nhau.

| Thành viên | Trách nhiệm chính | Sản phẩm | Rà soát chéo |
|---|---|---|---|
| A | Kiến trúc, vòng đời TLS và Wireshark | Chương 2, 4, Hình 8.1–8.2 | B kiểm tra diễn giải bắt tay |
| B | Mật mã, chứng chỉ và OpenSSL | Chương 3, Bảng 7.1 và 8.1 | C kiểm tra tên máy chủ và chứng chỉ đang phục vụ |
| C | Flask, Nginx, Docker Compose | Chương 7, kiểm thử ứng dụng và thay đổi cấu hình | D đối chiếu từng thay đổi với tiêu chí |
| D | Đánh giá cấu hình và tổng hợp | Chương 5–6, Bảng 8.2–8.4, danh mục bằng chứng | A kiểm tra nguồn và giới hạn kết luận |

| Ngày dự kiến | Việc chính | Mốc hoàn thành |
|---|---|---|
| 1 | Chốt phạm vi, phân công, kiểm tra môi trường, đối chiếu chương 1–5 | Mọi người thống nhất ba câu hỏi và tiêu chí trước khi đo |
| 2–3 | Dựng website, chuẩn bị chứng chỉ, kết nối Nginx và Flask | Chạy lại từ môi trường sạch, đạt kiểm thử cơ bản |
| 4 | Xác minh V1–V3, ghi phiên bản và bộ mã | Bảng 8.1 có dữ liệu và giải thích |
| 5 | Thu lưu lượng đối chứng, chọn bắt tay đầy đủ | Hai hình có số khung tin và vị trí thu |
| 6 | Đánh giá cấu hình ban đầu, kiểm tra bằng chứng | Bảng 8.2 và danh sách vấn đề cần xác minh |
| 7 | Xét từng sai lệch, điều chỉnh khi cần, kiểm tra hồi quy | Bảng 8.3 và bản cấu hình có thể khôi phục |
| 8 | Đánh giá lại, kiểm tra lặp lại và rà soát độc lập | Bảng 8.4 và kết luận cho từng tiêu chí |
| 9 | Ghép chương 7–9, rà soát nguồn, hình, bảng và nội dung nhạy cảm | Bản báo cáo sẵn sàng in thử |
| 10 | Chạy thử trên máy trình diễn và tổng duyệt hai lượt | Demo đủ 10 phút, có phương án dùng dữ liệu lưu sẵn |

## 6. Ghép báo cáo và bảo vệ

### 6.1. Phân bổ 30 trang nội dung chính

| Chương | Trang dự kiến | Câu hỏi hoặc kết quả chính |
|---|---|---|
| [1. Introduction](../Docs/websecapp/Report.md#1-introduction) | 1 | Ba câu hỏi của đề tài và phạm vi website |
| [2. SSL/TLS Fundamentals and Architecture](../Docs/websecapp/Report.md#2-ssltls-fundamentals-and-architecture) | 2–4 | TLS nằm ở đâu trong đường truyền HTTP qua TCP? |
| [3. Cryptography and Digital Certificates](../Docs/websecapp/Report.md#3-cryptography-and-digital-certificates) | 5–7 | Chứng chỉ tự ký và kiểm tra SAN giải quyết những gì? |
| [4. TLS Connection Lifecycle](../Docs/websecapp/Report.md#4-tls-connection-lifecycle) | 8–11 | Khác biệt giữa bắt tay TLS 1.2 và 1.3, bảo vệ bản ghi |
| [5. Applications, Advantages, and Limitations](../Docs/websecapp/Report.md#5-applications-advantages-and-limitations) | 12–14 | Những chặng nào được bảo vệ và những giới hạn còn lại? |
| [6. Experimental Design and Evaluation](../Docs/websecapp/Report.md#6-experimental-design-and-evaluation) | 15–16 | Thiết kế sáu giai đoạn và cách diễn giải bằng chứng |
| 7. Website Implementation and HTTPS Configuration | 17–22 | Kiến trúc triển khai, chứng chỉ, cấu hình, khả năng dựng lại |
| 8. Demonstration and Evaluation | 23–29 | So sánh có kiểm soát, hình và bảng từ phép đo |
| 9. Conclusion | 30 | Trả lời từng câu hỏi ở mục 1.2 và nêu giới hạn |

Trước khi chốt bản in, đối chiếu mục lục, hình, bảng và mã lần đo. Chương 7–8 cần ghi rõ hai cổng dùng cùng dữ liệu đăng nhập giả lập công khai. Không dùng khóa riêng của cổng sinh viên qua HTTP.

### 6.2. Kịch bản trình diễn 10 phút

| Thời gian | Thao tác | Thông điệp cần nói |
|---|---|---|
| 00:00–01:00 | Mở sơ đồ và trang đăng nhập | Chỉ ra nơi TLS bắt đầu và kết thúc |
| 01:00–02:00 | Giới thiệu chứng chỉ đang phục vụ | Đối chiếu dấu vân tay và SAN |
| 02:00–03:30 | Trình bày V1, V2 và V3 | Tin cậy và khớp tên là hai phép kiểm tra riêng |
| 03:30–05:30 | Đặt hai ảnh lưu lượng cạnh nhau | Dữ liệu biểu mẫu thay đổi khả năng quan sát thế nào? |
| 05:30–06:30 | Đối chiếu hai bắt tay | Giải thích thông điệp nào còn đọc được |
| 06:30–08:00 | Mở bảng đánh giá ban đầu và quyết định cấu hình | Phân biệt kết quả một phiên và chính sách máy chủ |
| 08:00–09:00 | Đối chiếu bảng trước/sau, mở lịch bằng tài khoản mẫu | Nêu thay đổi có bằng chứng và xác nhận luồng hợp lệ |
| 09:00–10:00 | Đăng xuất, tổng kết | Trả lời ba câu hỏi, nêu một giới hạn và đóng đường HTTP đối chứng |

### 6.3. Điều kiện hoàn thành

- [ ] Thành viên khác dựng lại được lab theo README, không cần nhận khóa riêng từ người tạo.
- [ ] Hai đường truyền chỉ hoạt động trong phạm vi đã duyệt. Có thể dừng lab mà không ảnh hưởng dự án Pentest.
- [ ] Mỗi giai đoạn có bằng chứng hoặc ghi rõ nguyên nhân chưa hoàn tất. Không tính phép kiểm tra lỗi là đạt.
- [ ] Đã soát riêng quyền truy cập, thông tin nhạy cảm và SHA-256 trước khi bàn giao.
- [ ] Báo cáo, bảng đánh giá và kịch bản trình diễn dùng cùng cấu hình, cùng dữ liệu và cùng kết luận.

## 7. Tài liệu sử dụng khi triển khai

- Đối chiếu cách tạo chứng chỉ và hành vi xác minh với [OpenSSL req](https://docs.openssl.org/3.5/man1/openssl-req/) và [OpenSSL s_client](https://docs.openssl.org/3.5/man1/openssl-s_client/).
- Rà soát tiêu chí cấu hình theo [RFC 9325](https://www.rfc-editor.org/rfc/rfc9325.html) và [tài liệu mô-đun TLS của Nginx](https://nginx.org/en/docs/http/ngx_http_ssl_module.html).
- Giải thích vai trò của hai công cụ theo [Wireshark TLS](https://wiki.wireshark.org/TLS) và [testssl.sh](https://testssl.sh/). Ghi phiên bản thực tế đã dùng vào hồ sơ từng đợt.
