# Thiết kế hệ thống Web-Sec — Cổng sinh viên với Nginx và Apache

Một sinh viên đăng nhập, xem thời khóa biểu rồi đăng ký học phần còn đúng một chỗ. Trong lúc đó, một máy chủ web tạm dừng để bảo trì. Hệ thống cần nhận ra sinh viên khi trình duyệt kết nối lại qua máy chủ còn lại, đồng thời chỉ ghi nhận một lần đăng ký.

Tình huống này nối ba câu hỏi của đồ án. Trình duyệt xác thực ai khi mở HTTPS? Dữ liệu được giải mã ở đâu? Khi kết nối TLS thay đổi, điều gì giữ cho giao dịch và phiên đăng nhập của sinh viên vẫn nhất quán?

Tài liệu cập nhật thiết kế giai đoạn 2 theo [cấu hình triển khai Portal](infra/compose.yaml) và mã nguồn trong kho. [Giới thiệu Web-Sec](Gioi-Thieu-Web-Sec.md) trình bày các màn hình theo vai trò. Mục 7 tách điều kiện nghiệm thu khỏi kết quả từng lượt chạy. Các tùy chỉnh riêng của bản WSL cục bộ không phải mặc định của kho mã.

## 1. Kiến trúc hệ thống

### 1.1. Kiến trúc tổng thể

HAProxy chuyển mỗi kết nối HTTPS đến Nginx hoặc Apache. Máy chủ web được chọn kết thúc TLS và chuyển yêu cầu đến ứng dụng Flask tương ứng qua Unix socket. Cả hai ứng dụng kết nối đến cùng một cơ sở dữ liệu PostgreSQL bằng TLS hai chiều (mTLS).

```mermaid
flowchart TB
    browser[Web Browser] -->|HTTPS| balancer[HAProxy Load Balancer]

    subgraph web[Web Server Layer]
        nginx[Nginx Web Server]
        apache[Apache HTTP Server]
    end

    subgraph apps[Application Layer]
        app_a[Flask Application A]
        app_b[Flask Application B]
    end

    subgraph data[Database Layer]
        db[(PostgreSQL Database)]
        volume[(Persistent Volume)]
    end

    subgraph pki[Certificate Management]
        openssl[OpenSSL Toolkit]
        cert[Self-Signed Server Certificate]
        ca[Internal Certificate Authority]
        openssl -->|Generates| cert
        openssl -->|Initializes| ca
    end

    balancer -->|TLS Passthrough| nginx
    balancer -->|TLS Passthrough| apache
    nginx -->|Unix Socket A| app_a
    apache -->|Unix Socket B| app_b
    app_a -->|mTLS| db
    app_b -->|mTLS| db
    db -->|Database Files| volume

    cert -.-> web
    ca -.->|Client Certificates| apps
    ca -.->|Server Certificate| db
```

*Hình 1. Kiến trúc tổng thể của cổng sinh viên. Các mũi tên nét đứt cho biết thành phần nào sử dụng từng loại chứng chỉ.*

Nhóm dùng OpenSSL để tạo chứng chỉ tự ký chung cho hai máy chủ web và thiết lập tổ chức chứng thực nội bộ (CA). CA nội bộ cấp chứng chỉ riêng cho từng ứng dụng và PostgreSQL để hai đầu kết nối xác thực lẫn nhau. Việc cấp chứng chỉ diễn ra ngoài luồng xử lý yêu cầu của sinh viên.

### 1.2. Kiến trúc triển khai

Trình duyệt chạy trên Windows. Nhóm dùng Ubuntu trên WSL 2 để làm việc với mã nguồn và chạy Docker Compose qua Docker Desktop. Xem [danh sách công nghệ](Tech-Stack.md) cho từng thành phần.

Sáu dịch vụ Linux gồm HAProxy, Nginx, Apache HTTP Server, hai bản ứng dụng Flask chạy bằng Gunicorn và một PostgreSQL. Hai nhánh web cùng hoạt động, dùng chung một phiên bản ứng dụng và cùng phục vụ `https://localhost`.

```mermaid
flowchart TB
    connection[/New TCP Connection/] -->|Port 443| select_backend

    subgraph lb[HAProxy Load Balancer]
        select_backend[Select Ready Backend] --> selected{Which Backend?}
        selected -->|None| close_connection[Close TCP Connection]
    end

    subgraph branch_a[Nginx + Flask A]
        tls_a[Terminate TLS] -->|Unix Socket A| read_a[Query Timetable]
    end

    subgraph branch_b[Apache + Flask B]
        tls_b[Terminate TLS] -->|Unix Socket B| read_b[Query Timetable]
    end

    selected -->|Nginx| tls_a
    selected -->|Apache| tls_b
    read_a -->|mTLS| db[(PostgreSQL Database)]
    read_b -->|mTLS| db
    db -->|Timetable Rows| render_page[Render Timetable]
    render_page --> timetable[/HTML Response/]
```

*Hình 2. Luồng tải thời khóa biểu của sinh viên đã đăng nhập. HAProxy chọn một nhánh cho mỗi kết nối TCP mới. Nếu cả hai nhánh đều chưa sẵn sàng, HAProxy đóng kết nối.*

PostgreSQL trả dữ liệu qua kết nối mTLS của ứng dụng đã gửi truy vấn. Chính ứng dụng đó tạo trang HTML ở bước `Render Timetable` và trả trang qua cùng Unix socket. Máy chủ web mã hóa phản hồi và gửi lại cho trình duyệt qua HAProxy.

[HAProxy ở chế độ TCP](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/tcp/) phân phối **kết nối TCP mới** theo vòng tròn giữa các nhánh sẵn sàng. Trình duyệt bắt tay TLS trực tiếp với [Nginx](https://nginx.org/en/docs/http/configuring_https_servers.html) hoặc [Apache mod_ssl](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html). HAProxy không cần khóa riêng của website. Nhiều yêu cầu trên một kết nối còn mở vẫn đi cùng nhánh.

| Ranh giới | Thành phần được kết nối | Dữ liệu đi qua |
|---|---|---|
| Loopback của Windows | Trình duyệt và HAProxy | Mặc định chỉ `lb` công bố `127.0.0.1:80` và `127.0.0.1:443`. Compose cho phép đổi cổng ngoài bằng `CAMPUS_HTTP_PORT` và `CAMPUS_HTTPS_PORT`. |
| Mạng web | HAProxy, Nginx và Apache | Luồng TLS trên cổng 443 của từng máy chủ. Chính sách cổng 80 được mô tả ở mục 5. |
| Hai volume socket riêng | Nginx với Portal A, Apache với Portal B | HTTP sau giải mã. Mỗi cặp tiến trình chỉ được truy cập socket của mình. |
| Mạng dữ liệu nội bộ | Portal A, Portal B và PostgreSQL | Kết nối PostgreSQL qua mTLS trên cổng 5432. Máy chủ web không tham gia mạng này. |

[Compose](https://docs.docker.com/compose/how-tos/networking/) tách mạng web và mạng dữ liệu. Mỗi ứng dụng chỉ cần tham gia mạng dữ liệu vì [Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass) và [Apache](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html#proxypass) chuyển HTTP qua Unix socket. Không công bố cổng ứng dụng hay cơ sở dữ liệu ra máy chủ. Socket nằm trên volume cục bộ có quyền truy cập giới hạn. Nginx và Apache đều đọc được nội dung sau giải mã.

[Gunicorn](portal/start.sh) chạy hai worker trên mỗi nhánh và lắng nghe tại `/socket/app.sock`. Tên đường dẫn giống nhau nhưng hai volume `socket_a` và `socket_b` độc lập. Web server chỉ gắn volume tương ứng ở chế độ đọc. PostgreSQL 18 lưu dữ liệu trong volume `records`.

## 2. Chứng chỉ và phạm vi tin cậy

| Kết nối | Bên chứng minh danh tính | Cấu hình trong kho |
|---|---|---|
| Trình duyệt → Nginx hoặc Apache | Máy chủ web | Cùng chứng chỉ máy chủ tự ký do OpenSSL tạo, SAN chỉ có `DNS:localhost`. Hỗ trợ TLS 1.2 và 1.3. |
| Portal A hoặc B → PostgreSQL | PostgreSQL | Chứng chỉ máy chủ do CA nội bộ cấp, SAN khớp tên dịch vụ `db`. Ứng dụng xác minh chuỗi và tên qua `sslmode=verify-full`. |
| PostgreSQL xác thực ứng dụng trên cùng kết nối | Từng bản ứng dụng | Hai chứng chỉ máy khách khác nhau. Danh tính `portal_a` và `portal_b` khớp hai vai trò đăng nhập có cùng quyền nghiệp vụ. |

[Script cấp chứng chỉ](web/certs.sh) tạo hai phạm vi tin cậy. [Nginx](web/nginx.conf) và [Apache](web/apache.conf) cấu hình TLS 1.2 và 1.3. Với TLS 1.2, hai máy chủ chọn các bộ mã ECDHE kết hợp AES-GCM hoặc ChaCha20-Poly1305. Phản hồi HTTPS trên cổng 443 có HSTS với `max-age=31536000` và `includeSubDomains`.

Ở tầng dữ liệu, [SQLAlchemy và psycopg](portal/campus/database.py) chọn vai trò theo biến `BRANCH`. [PostgreSQL](database/pg_hba.conf) dùng quy tắc `hostssl` với phương thức `cert` cho hai vai trò trên cơ sở dữ liệu `campus`. Kết nối quản trị cục bộ của người dùng hệ điều hành `postgres` dùng `peer`.

Chứng chỉ tự ký của website đáp ứng đề Web Security. CA nội bộ chỉ phục vụ tầng dữ liệu. Xác thực hai chiều ở tầng này minh họa mTLS trong Chương 5. PostgreSQL dùng xác thực bằng chứng chỉ cho hai vai trò ứng dụng và chỉ chấp nhận kết nối đã mã hóa từ mạng dữ liệu. Quyền thay đổi cấu trúc bảng thuộc vai trò triển khai riêng. Xem tài liệu PostgreSQL về [xác minh máy chủ](https://www.postgresql.org/docs/current/libpq-ssl.html) và [xác minh máy khách](https://www.postgresql.org/docs/current/ssl-tcp.html).

Hai máy chủ web dùng chung khóa riêng để giữ nguyên dấu vân tay của chứng chỉ qua mọi lượt truy cập. Đổi lại, nếu một bản sao khóa bị lộ thì phải thay khóa và chứng chỉ trên cả hai nhánh. Chỉ hai dịch vụ web được gắn khóa này ở chế độ chỉ đọc. Khóa CA nằm ngoài các dịch vụ đang chạy. Không đưa khóa riêng vào Git, image hay báo cáo.

Khi thay chứng chỉ tự ký, phân phối bản công khai mới cho máy khách lab qua kênh tin cậy, đối chiếu dấu vân tay SHA-256 và cho phép cả hai chứng chỉ trong thời gian chuyển đổi. Lần lượt rút từng nhánh khỏi luồng kết nối mới, thay cặp khóa và chứng chỉ, xác nhận sẵn sàng rồi đưa nhánh trở lại. Chỉ gỡ tin cậy chứng chỉ cũ khi cả hai nhánh đã chuyển xong. Thực hiện ba lượt bên dưới sau khi cấu hình đã ổn định.

| Lượt theo Bảng 3.3 | URL | Tin cậy chứng chỉ | Kết quả dự kiến |
|---|---|---|---|
| 1 | `https://localhost/login` | Chưa | Tên khớp, máy khách cảnh báo về độ tin cậy. |
| 2 | `https://localhost/login` | Có | Xác minh thành công, biểu mẫu hiển thị. |
| 3 | `https://127.0.0.1/login` | Có | Xác minh địa chỉ thất bại vì thiếu SAN loại IP. |

Cả hai web server dùng chứng chỉ này làm mặc định, kể cả khi máy khách truy cập bằng IP. Dùng máy khách hỗ trợ tin cậy trực tiếp chứng chỉ máy chủ và vẫn kiểm tra tên. Bỏ qua cảnh báo không chứng minh xác minh thành công. [RFC 9525, mục 6.4](https://www.rfc-editor.org/rfc/rfc9525.html#section-6.4) giải thích vì sao địa chỉ IP cần mục SAN tương ứng.

## 3. Chức năng và mô hình dữ liệu

### 3.1. Định tuyến và phân quyền

Cổng Web-Sec có hai vai trò Student và Admin. Flask kiểm tra phiên và quyền theo Blueprint trước khi xử lý yêu cầu. Các route dùng chung có danh sách cho phép riêng. [Dữ liệu khởi tạo](database/init.sql) và [bản nâng cấp](database/upgrade.sql) tạo hai sinh viên và tám học phần trong học kỳ 1 năm học 2026–2027. SV001 có IT101, SV002 có IT205, IT303 có sức chứa một người. Với mã nguồn mặc định, [tiện ích tạo quản trị viên](database/admin.py) cấp tài khoản ADMIN riêng một lần.

[Flask](portal/app.py) giới hạn nội dung yêu cầu ở 8 KiB. Trong chế độ Portal, [lớp xác thực](portal/campus/auth.py) kiểm tra loại biểu mẫu và từ chối trường POST lặp. Đăng nhập kiểm tra `Origin` theo `PORTAL_ORIGIN` (mặc định `https://localhost`). Các POST nghiệp vụ yêu cầu phiên hợp lệ, đúng vai trò và mã CSRF gắn với phiên. Tài khoản bị vô hiệu hóa mất các phiên đang có.

| Yêu cầu | Xử lý tại ứng dụng | Phản hồi |
|---|---|---|
| `GET /login`, `POST /login` | Hiển thị biểu mẫu, xác thực tài khoản mẫu và tạo phiên mới khi thành công. | Thành công trả 303 đến `/dashboard` hoặc `/admin`. Sai thông tin đăng nhập trả 401. |
| `GET /timetable` | Lấy sinh viên từ phiên đã xác thực và truy vấn lịch học của người đó. | Thời khóa biểu cá nhân. |
| `GET /sections` | Đọc lịch và số chỗ còn lại của từng lớp. | Danh sách lớp ở thời điểm tải trang. |
| `POST /enrollments` | Kiểm tra phiên, mã chống CSRF và xử lý đăng ký trong một giao dịch. | 200 kèm biên nhận mới hoặc cũ. Trả 409 nếu lớp đóng, đầy hoặc trùng lịch. |
| `GET /dashboard`, `GET /profile`, `GET /history` | Chỉ đọc dữ liệu của sinh viên trong phiên. | Tổng quan, hồ sơ, lịch sử. |
| `GET /receipts/<uuid>`, `POST /cancel/<uuid>` | Kiểm tra chủ biên nhận và trạng thái lớp khi hủy. | Biên nhận hoặc quay về /sections. |
| `POST /password` | Đổi mật khẩu và thu hồi các phiên khác. | 303 về `/profile` hoặc `/admin`. |
| `GET /admin/*` | Admin xem sinh viên, học phần, danh sách lớp, nhật ký và thống kê. | HTML hoặc revision dạng JSON. |
| `POST /admin/save/<kind>`, `POST /admin/demo/<op>` | Kiểm tra vai trò, CSRF, dữ liệu và ràng buộc DB. | Quay về trang quản lý tương ứng. |
| `POST /logout` | Kiểm tra mã chống CSRF, thu hồi phiên trong PostgreSQL và xóa cookie. | Chuyển về trang đăng nhập. |

[Quản trị viên](portal/campus/admin.py) có thể thêm và chỉnh sửa sinh viên hoặc học phần. Sức chứa hợp lệ từ 1 đến 10.000, tín chỉ từ 1 đến 20. Hệ thống từ chối hạ sức chứa xuống dưới sĩ số hiện tại và từ chối đổi lịch nếu gây trùng giờ cho người đang học. Khi đọc trang quản trị, ứng dụng dùng `REPEATABLE READ` để các truy vấn trên cùng trang thấy dữ liệu nhất quán.

### 3.2. Dữ liệu hiện hành và lịch sử

```mermaid
erDiagram
    STUDENT ||--o{ APP_SESSION : opens
    STUDENT ||--o{ ENROLLMENT : makes
    SECTION ||--o{ ENROLLMENT : accepts
    STUDENT ||--o{ ACTIVITY : performs
    STUDENT ||--o| AUTH_WINDOW : limits
    SECTION o|--o{ ACTIVITY : concerns
    AUTH_WINDOW {
        uuid account PK, FK
        datetime started
        int attempts
    }
    REGISTRATION_TOTALS {
        boolean singleton PK
        bigint revision
        bigint requests
        bigint successful
        bigint full_count
        bigint cancelled
    }
    ACTIVITY {
        bigint id PK
        datetime happened
        uuid actor FK
        uuid section_id FK
        uuid receipt
        string target
        string branch
        int elapsed
        string action
        string outcome
        string request_id
        int schema_version
        string source
        jsonb detail
    }
    STUDENT {
        string role
        boolean active
        uuid id PK
        string student_code UK
        string password_hash
    }
    APP_SESSION {
        string token_hash PK
        uuid student_id FK
        datetime expires_at
    }
    SECTION {
        uuid id PK
        string course_code
        string term
        string time_slot
        int weekday
        int start_minute
        int end_minute
        int capacity
        int credits
        boolean opened
    }
    ENROLLMENT {
        uuid receipt_id PK
        uuid student_id FK
        uuid section_id FK
        datetime created_at
    }
```

*Hình 3. Một bản ghi đăng ký liên kết sinh viên với lớp học phần. Biên nhận cho phép đối chiếu lại kết quả khi phản hồi bị gián đoạn.*

Bảng `enrollment` chỉ chứa đăng ký còn hiệu lực. Bảng `activity` giữ sự kiện và thông tin học phần tại thời điểm giao dịch. Trường `activity.receipt` vẫn còn sau khi xóa đăng ký. Chỉ mục `first_receipt` giới hạn mỗi mã biên nhận ở một sự kiện đăng ký thành công. Bảng một dòng `registration_totals` do trigger cập nhật, không có khóa ngoại đến từng sự kiện.

### 3.3. Phiên ứng dụng

Hai ứng dụng dùng chung bảng phiên. Trình duyệt giữ mã phiên ngẫu nhiên trong [cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie) `__Host-campus` có `Secure`, `HttpOnly`, `SameSite=Lax` và `Path=/`. Cơ sở dữ liệu chỉ lưu giá trị băm của mã phiên. Với thời hạn 30 phút kể từ lúc đăng nhập, cả hai nhánh phải từ chối phiên đã hết hạn hoặc đã đăng xuất. Định danh sinh viên luôn lấy từ phiên phía máy chủ.

**Phiên đăng nhập độc lập với kết nối TLS.** Trình duyệt có thể bắt tay TLS mới với Apache và tiếp tục xem thời khóa biểu đã mở qua Nginx. Hai web server không cần chia sẻ khóa vé phiên TLS. Việc đăng nhập lại chỉ phụ thuộc vào trạng thái phiên ứng dụng còn hợp lệ.

## 4. Giao dịch khi thay đổi máy chủ web

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Nginx + Portal A
    participant P as PostgreSQL
    participant C as Apache + Portal B
    B->>A: Sign in over HTTPS
    A->>P: Create session over mTLS
    P-->>A: Session stored
    A-->>B: Set secure cookie
    Note over B,C: New TCP connection after A goes offline
    B->>C: Open timetable over HTTPS
    C->>P: Validate session and load timetable
    P-->>C: Student timetable
    C-->>B: Display timetable
    B->>C: Enroll in section
    C->>P: Lock schedule, student and section
    C->>P: Read enrollment, seats and timetable
    alt Already enrolled
        C->>P: Record repeat and keep existing receipt
    else Closed, full or conflicting
        C->>P: Record refusal without adding enrollment
    else Eligible
        C->>P: Insert enrollment and record success
    end
    C->>P: Commit transaction
    P-->>C: Commit confirmed
    C-->>B: Show outcome
```

*Hình 4. HAProxy được lược bỏ để làm rõ hai đầu của từng kết nối. Mỗi nhánh gộp máy chủ web và ứng dụng tương ứng.*

### 4.1. Quyết định cấp chỗ

[Luồng đăng ký](portal/campus/student.py) thực hiện các bước sau trong một giao dịch PostgreSQL ở mức mặc định `READ COMMITTED`.

1. Lấy khóa tư vấn dùng chung cho lịch, khóa riêng theo sinh viên rồi [khóa hàng của lớp](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS) bằng `FOR UPDATE`. Hai sinh viên tranh chỗ cuối phải lần lượt đi qua bước khóa lớp. Hai yêu cầu của cùng sinh viên cũng được xử lý tuần tự.
2. [Đọc lại danh sách lớp và lịch cá nhân](portal/campus/catalog.py) sau khi có khóa. [Quy tắc lựa chọn](portal/campus/domain.py) ưu tiên đăng ký đã có, sau đó xét lần lượt trạng thái đóng, hết chỗ và trùng lịch. Hai buổi học liền nhau được phép nếu giờ kết thúc của buổi trước bằng giờ bắt đầu buổi sau.
3. Nếu đủ điều kiện, thêm một hàng `enrollment` và nhận UUID biên nhận. Ràng buộc duy nhất trên `(student_id, section_id)` giới hạn một đăng ký hiện hành cho mỗi cặp sinh viên và lớp. Ghi sự kiện trong cùng giao dịch, kể cả khi từ chối hoặc trả lại biên nhận đã có.

Nếu mất phản hồi sau khi ghi thành công, sinh viên có thể xem lại lịch. Khi đăng ký còn hiệu lực, gửi lại cùng lựa chọn trả biên nhận cũ và thêm một sự kiện “Đã đăng ký”. HAProxy không tự phát lại giao dịch.

### 4.2. Hủy đăng ký và đổi lịch

Khi hủy, ứng dụng khóa lớp tương ứng. Hàm `portal_change` xác nhận phiên, chủ biên nhận và trạng thái mở của lớp trước khi xóa đăng ký. Sự kiện hủy và việc trả chỗ cùng có hiệu lực khi giao dịch hoàn tất. Nếu đăng ký lại thành công sau đó, sinh viên nhận UUID mới.

Khi sửa lịch, quản trị viên cần khóa tư vấn độc quyền trên cùng tài nguyên mà luồng đăng ký khóa dùng chung. Ứng dụng kiểm tra lịch mới với các lớp khác của những sinh viên đã đăng ký trước khi cập nhật.

### 4.3. Dữ liệu và nhật ký

- `section.time_slot` giữ nhãn đã phát hành. PostgreSQL kiểm tra định dạng và sinh ba cột số `weekday`, `start_minute` và `end_minute`. Hai khoảng có chung mốc kết thúc và bắt đầu được phép liền nhau.
- [Nhật ký nghiệp vụ](portal/campus/activity.py) và bộ đếm được cập nhật trong cùng giao dịch. Trigger tăng `revision` khi thêm sự kiện có `section_id`. Tổng lượt yêu cầu có thể lớn hơn số lượt thành công. Sĩ số hiện tại được tính từ `enrollment`.
- [Trang quản lý đăng ký](portal/templates/admin/activity.html) hiển thị tối đa 50 dòng mỗi trang. Ở trang đầu, [JavaScript](portal/static/app.js) kiểm tra `/admin/registrations/revision` theo chu kỳ hai giây và cập nhật bảng khi số phiên bản thay đổi. Tạm dừng khi thẻ bị ẩn, có hộp thoại mở, con trỏ ở bộ lọc hoặc người dùng chọn tạm dừng. Lọc và xuất CSV chỉ áp dụng cho trang hiện tại.

- Log truy cập JSON v1 gồm `schema_version`, `source`, `timestamp` có múi giờ, `request_id`, `status` và `elapsed_ms`. Mỗi thành phần đo thời gian tại tầng của mình. Mã request nối sự kiện web, portal và `activity` khi có ghi nghiệp vụ. Log chẩn đoán lỗi DB có thêm loại lỗi và SQLSTATE khi có. Không lưu request body hay cookie trong log.
- `activity.source` phân biệt `portal`, `enrollment` khi phục dựng biên nhận và `legacy` với bản ghi cũ. Bản ghi cũ có thể thiếu request ID. Trường `detail` giữ snapshot học phần khi ghi. Thời gian hiển thị dùng Asia/Ho_Chi_Minh.
- Đăng nhập và đổi mật khẩu dùng chung bộ đếm `auth_window` của từng tài khoản trên cả hai nhánh. Giới hạn là 10 lượt xác thực trong 60 giây kể từ lượt đầu, kể cả lượt thành công. [Ứng dụng](portal/campus/responses.py) trả HTTP 429 với `Retry-After: 60` khi vượt hạn mức.

## 5. Hai chế độ vận hành

| Chế độ | Cổng 80 | Cổng 443 | Trạng thái ứng dụng |
|---|---|---|---|
| [Portal mặc định](infra/portal.cfg) | GET và HEAD trả 308 về `https://localhost`, giữ đường dẫn và chuỗi truy vấn. Phương thức khác trả 403. | HAProxy phân phối kết nối đến Nginx hoặc Apache. | Hai Portal dùng chung phiên và dữ liệu qua PostgreSQL. |
| [Đối chứng](infra/demo.cfg) | HAProxy chuyển TCP đến Nginx cổng 80. | HAProxy chuyển TCP đến Nginx cổng 443. | Portal A hiển thị biểu mẫu `/login`, chỉ nhận `sample=SV-DEMO`, không tạo phiên hay ghi đăng ký. |

**Phân biệt với trang quản trị dữ liệu mẫu.** Trong chế độ Portal, [trang `/admin/demo`](portal/templates/admin/demo.html) yêu cầu quản trị viên nhập `IT303` để xác nhận thay đổi dữ liệu. `reset` chỉ gỡ đăng ký IT303 của SV001 và SV002. `restore` còn khôi phục IT101 cho SV001 và IT205 cho SV002, gỡ đăng ký chéo của hai lớp đó và mở IT303 với một chỗ. Nếu IT303 có người khác đăng ký hoặc việc khôi phục vi phạm sức chứa hay lịch học, giao dịch bị hủy. Cả hai thao tác giữ lịch sử và không chuyển chế độ HAProxy.

Dùng hồ sơ trình duyệt riêng cho đối chứng vì [HSTS](https://www.rfc-editor.org/rfc/rfc6797.html) hoặc chế độ tự nâng cấp HTTPS có thể làm mất lượt HTTP. Chuyển hướng sau khi nhận POST không bảo vệ được dữ liệu đã gửi. Phần minh họa chỉ dùng dữ liệu hư cấu.

## 6. Vận hành và giới hạn chịu lỗi

HAProxy sử dụng [kiểm tra trạng thái qua HTTPS](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/reliability/health-checks/) riêng cho từng nhánh với tên `localhost`. Đường dẫn nội bộ `/readyz` trả thành công khi web server chuyển được yêu cầu qua socket, ứng dụng sẵn sàng và truy vấn đọc tối thiểu tới PostgreSQL thành công. HAProxy dùng bản công khai của chứng chỉ cho kết nối kiểm tra riêng. Lưu lượng từ trình duyệt vẫn đi qua ở tầng TCP.

Trong chế độ Portal, HAProxy kết nối riêng đến cổng nội bộ 8443 của mỗi web server và yêu cầu HTTP 200. [Ứng dụng](portal/app.py) kiểm tra `X-Listener` do web server đặt và thực hiện truy vấn đọc trên `section` và `registration_totals`. HAProxy khởi tạo cả hai nhánh ở trạng thái DOWN, kiểm tra định kỳ mỗi 2 giây, dùng khoảng 500 ms khi chuyển trạng thái, loại nhánh sau 3 lần lỗi và đưa lại sau 2 lần thành công. Mục tiêu 10 giây áp dụng cho kết nối mới khi nhánh còn lại sẵn sàng.

| Sự cố | Hành vi mong đợi | Giới hạn |
|---|---|---|
| Một web server hoặc Gunicorn dừng | HAProxy ngừng cấp kết nối mới cho nhánh lỗi. Phiên còn hạn dùng được ở nhánh kia. | Kết nối đang mở có thể bị ngắt. |
| PostgreSQL ngừng phục vụ | Dừng xác nhận đăng nhập và đăng ký. Hai nhánh chuyển sang trạng thái chưa sẵn sàng. | Khi không còn nhánh phục vụ, trình duyệt có thể gặp lỗi kết nối trước khi có phản hồi HTTP. |
| HAProxy, Docker Engine hoặc máy Windows dừng | Dịch vụ gián đoạn cho đến khi khôi phục. | Kiến trúc chỉ dự phòng ở tầng web và ứng dụng trên cùng một máy. |

Mỗi web server tạo `X-Request-ID` và chuyển cho ứng dụng. Phản hồi động của Flask có `X-Request-ID`, `X-Branch` và `Cache-Control: no-store`. Đối chiếu mã yêu cầu giữa nhật ký web, ứng dụng và sự kiện nghiệp vụ theo mục 4.3.

Volume `records` giữ dữ liệu khi tạo lại container với cùng volume. Khi tạm ngưng ghi, [tiện ích kiểm tra phục hồi](database/verify-restore.sh) lưu bản sao trong `secrets` và phục hồi vào cơ sở dữ liệu riêng trong cùng cụm. [Truy vấn đối chiếu](database/verify.sql) so số hàng và tổng kiểm tra của năm bảng nghiệp vụ. Bản phục hồi có `app_session` và `auth_window` trống. Phiên trên cơ sở dữ liệu gốc không bị thu hồi bởi phép thử này.

## 7. Tiêu chí nghiệm thu và phạm vi báo cáo

### 7.1. Tiêu chí nghiệm thu

Bảy tiêu chí dưới đây giữ mã của thiết kế giai đoạn 2. [Tài liệu kiểm thử](infra/tests/testing.md#nghiem-thu) đối chiếu từng tiêu chí với hai bộ mã trong [phiếu kết quả](infra/tests/Test-Run.csv).

| Mã | Tình huống | Điều kiện đạt |
|---|---|---|
| WS-01 | Đăng nhập trên cổng HTTPS | Hiển thị đúng lịch học. Có bản ghi phục vụ thành công tại cả hai nhánh qua các kết nối khác nhau. |
| WS-02 | Ba lượt xác minh ở mục 2 | Phân biệt được thiếu tin cậy với sai địa chỉ, giữ nguyên dấu vân tay chứng chỉ. |
| WS-03 | Cùng biểu mẫu qua HTTP và HTTPS | Hai lượt có cùng dữ liệu mẫu. Giải thích được dữ liệu hiển thị ở hai đầu và phạm vi được TLS bảo vệ. |
| HA-01 | Bảo trì một nhánh sau khi đăng nhập | Kết nối mới qua nhánh còn lại trong mục tiêu 10 giây, phiên còn hạn vẫn dùng được. |
| DATA-01 | Hai sinh viên đăng ký chỗ cuối cùng | Chỉ một đăng ký mới được xác nhận. Sĩ số không vượt sức chứa. |
| DATA-02 | Phản hồi bị mất sau khi ghi thành công | Gửi lại cùng đăng ký trả đúng mã biên nhận cũ. |
| DATA-03 | Khôi phục dữ liệu mẫu | Đối chiếu được biên nhận và sĩ số, phiên trước khi phục hồi hết hiệu lực. |

### 7.2. Báo cáo Web Security

[Chương 1 và Bảng 3.3](../Docs/Report.md) xác định các tình huống thực nghiệm. Theo [đề cương](../Docs/research/layout.md), Chương 6 mô tả kiến trúc và chức năng, Chương 7 trình bày OpenSSL cùng hai mô hình tin cậy, Chương 8 ghi kết quả thực tế và giới hạn.

### 7.3. Phạm vi của báo cáo riêng

[Báo cáo Pentest](../Docs/Pentest-Report.md) phân biệt lab cô lập ở mục 5.1 và cụm Web-Sec Portal ở mục 5.2. Bốn cấu hình HTTPS và một điểm đối chứng HTTP của lab cô lập thuộc [Compose riêng](compose.yaml). Sơ đồ sáu dịch vụ trong tài liệu này chỉ mô tả [Portal](infra/compose.yaml). Cổng 8443 nội bộ dành cho kiểm tra trạng thái của Portal khác với cổng 8443 công bố trên máy chủ của lab cô lập.

### 7.4. Cách đọc kết quả giai đoạn 4

Phiếu có 34 mã gốc và 58 mã mở rộng, trong đó một số mã cùng quan sát một hành vi. Khi tổng hợp theo bảy tiêu chí, ghi rõ môi trường, lần chạy, bằng chứng và nguồn xác nhận. Tách kết quả do người thực hiện xác nhận khỏi số liệu có bản ghi kèm theo.

- **HA-01** có ngưỡng 10 giây. Phiếu mở rộng đo đến kết nối mới thành công đầu tiên kể từ lúc bắt đầu bảo trì. Ca gốc HA08 đo từ khi lệnh dừng hoàn tất đến ba lần tải lịch đúng liên tiếp. Ghi riêng hai khoảng thời gian.
- **DATA-02** cần phân biệt việc gửi lại sau thành công với trường hợp mất phản hồi sau khi ghi. Chỉ bằng chứng của lượt gửi lại chưa mô tả được thời điểm mất phản hồi.

## 8. Triển khai và vận hành

1. Dùng bản mã nguồn trên hệ thống tệp Linux của WSL 2. Xem [hướng dẫn triển khai](infra/README.md) để tạo chứng chỉ lần đầu và chọn đúng dự án Compose.
2. Với volume mới, PostgreSQL chạy `init.sql` rồi nạp `upgrade.sql`. Với volume cũ, sao lưu và thực hiện quy trình nâng cấp trước khi chạy phiên bản ứng dụng mới.
3. Compose đợi PostgreSQL báo healthy trước khi khởi động hai Portal. Kiểm tra riêng trạng thái UP của từng nhánh ở HAProxy trước khi mở [trang đăng nhập](https://localhost/login).
4. Ghi tên dự án, chế độ và trạng thái dữ liệu ban đầu vào [phiếu kiểm thử](infra/tests/testing.md). Bảo quản thông tin đăng nhập và bản sao dữ liệu ngoài Git.
