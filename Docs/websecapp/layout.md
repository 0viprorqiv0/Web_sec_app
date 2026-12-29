# SSL/TLS: Architecture, Operation, Applications, and HTTPS Website Implementation with a Self-Signed Certificate

**Bố cục báo cáo tiếng Anh · Chương 1–9 · 25 trang nội dung chính (không tính bìa, mục lục và tài liệu tham khảo)**

Trang 1 bắt đầu từ *Introduction*. Trang 25 kết thúc ở *Conclusion*. Mỗi trang đã dành chỗ cho hình, bảng và chú thích. Các liên kết ở Chương 1–9 dẫn đến [bản thảo tiếng Anh](Report.md) đã hoàn thiện kèm bằng chứng thực nghiệm lượt `20261228T180654Z`. Số trang sẽ được cập nhật sau khi dàn bản in.

| Phần | Chương | Trang | Số trang |
|---|---|:---:|---:|
| Mở đầu | [1. Introduction](Report.md#1-introduction) | 1 | 1 |
| Lý thuyết | [2. SSL/TLS Fundamentals and Architecture](Report.md#2-ssltls-fundamentals-and-architecture) | 2–3 | 2 |
|  | [3. Cryptography and Digital Certificates](Report.md#3-cryptography-and-digital-certificates) | 4–6 | 3 |
|  | [4. TLS Connection Lifecycle](Report.md#4-tls-connection-lifecycle) | 7–10 | 4 |
|  | [5. Applications, Advantages, and Limitations](Report.md#5-applications-advantages-and-limitations) | 11–13 | 3 |
| Thực hành | [6. Experimental Design and Evaluation](Report.md#6-experimental-design-and-evaluation) | 14 | 1 |
|  | [7. Website Implementation and HTTPS Configuration](Report.md#7-website-implementation-and-https-configuration) | 15–19 | 5 |
|  | [8. Demonstration and Evaluation](Report.md#8-demonstration-and-evaluation) | 20–24 | 5 |
| Kết luận | [9. Conclusion](Report.md#9-conclusion) | 25 | 1 |
| | **Tổng cộng nội dung chính** | **1–25** | **25** |

## Front Matter — Ngoài 25 trang

- **Cover Page** — Tên trường, học phần, giảng viên, tên đề tài tiếng Anh, số nhóm, họ tên và mã sinh viên của cả 4 thành viên, ngày nộp.
- **Table of Contents** — Mục lục hai cấp gồm chương, mục và số trang.

## 1. Introduction — Trang 1

Mở đầu bằng một sinh viên đăng nhập để xem thời khóa biểu. Trường mật khẩu đã che ký tự trên màn hình. Người quan sát đường truyền có đọc được dữ liệu sinh viên vừa gửi không?

| Mục | Nội dung |
|---|---|
| [1.1 Background and Motivation](Report.md#11-background-and-motivation) | Theo dõi biểu mẫu từ trình duyệt đến website. Giải thích rủi ro lộ mật khẩu và thay đổi nội dung phản hồi qua HTTP. |
| [1.2 Project Objectives](Report.md#12-project-objectives) | Đặt ba câu hỏi cho phần thực nghiệm. Máy khách xác minh máy chủ thế nào? Người quan sát thấy gì? Nginx còn chấp nhận những cấu hình TLS nào ngoài kết nối vừa quan sát? |
| [1.3 Scope and Methodology](Report.md#13-scope-and-methodology) | Giới hạn thử nghiệm ở website cục bộ, tài khoản giả lập và TLS 1.2/1.3. Giới thiệu phép so sánh HTTP với HTTPS và phép so sánh cấu hình trước với sau khi gia cố. |

## Part I. Theoretical Foundations — Trang 2–13 · 12 trang

### 2. SSL/TLS Fundamentals and Architecture — Trang 2–3

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 2 | [2.1 Overview, Security Objectives, and Evolution](Report.md#21-overview-security-objectives-and-evolution) | **Bảng 2.1** tóm tắt quá trình chuyển từ SSL sang TLS. Dùng yêu cầu đăng nhập để giải thích xác thực máy chủ, tính bí mật và tính toàn vẹn. |
| 3 | [2.2 TLS in the Network Stack](Report.md#22-tls-in-the-network-stack) · [2.3 Protocol Components and State](Report.md#23-protocol-components-and-state) | **Hình 2.1** lần theo yêu cầu HTTP qua lớp bản ghi TLS xuống TCP. **Bảng 2.2** phân biệt Handshake, Record, Alert và ChangeCipherSpec. |

### 3. Cryptography and Digital Certificates — Trang 4–6

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 4 | [3.1 Cryptographic Mechanisms and Cipher Suites](Report.md#31-cryptographic-mechanisms-and-cipher-suites) | **Bảng 3.1** nối ECDHE, chữ ký số, hàm băm và AEAD với từng nhiệm vụ trong kết nối. Đọc tên một bộ mã TLS 1.2 và một bộ mã TLS 1.3. |
| 5 | [3.2 PKI, X.509, and Certificate Validation](Report.md#32-pki-x509-and-certificate-validation) | **Hình 3.1** minh họa chuỗi chứng chỉ CA. Đối chiếu với website dùng chứng chỉ máy chủ tự ký trực tiếp. Giải thích vai trò của điểm neo tin cậy, thời hạn và SAN. |
| 6 | [3.3 Self-Signed Certificates and Trust Models](Report.md#33-self-signed-certificates-and-trust-models) | **Bảng 3.2** so sánh các mô hình tin cậy. **Bảng 3.3** dự đoán ba lần xác minh với cùng chứng chỉ chỉ có `DNS:localhost`. Lượt 1–2 thay đổi độ tin cậy, lượt 2–3 đổi tên DNS sang địa chỉ IP. |

### 4. TLS Connection Lifecycle — Trang 7–10

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 7 | [4.1 Connection Establishment and TLS 1.2 Handshake](Report.md#41-connection-establishment-and-tls-12-handshake) | **Hình 4.1** theo dõi kết nối TCP và bắt tay đầy đủ TLS 1.2 với ECDHE đến khi trình duyệt gửi `GET /login`. |
| 8 | [4.2 TLS 1.3 Handshake and Peer Authentication](Report.md#42-tls-13-handshake-and-peer-authentication) | **Hình 4.2** đánh dấu thời điểm bắt đầu mã hóa thông điệp bắt tay TLS 1.3. **Bảng 4.1** so sánh số vòng khứ hồi và khả năng quan sát chứng chỉ trong hai phiên bản. |
| 9 | [4.3 Key Derivation and Record Protection](Report.md#43-key-derivation-and-record-protection) | **Hình 4.3** mô tả một bản ghi TLS 1.3. Giải thích khóa riêng cho từng chiều truyền và cách bên nhận phát hiện bản ghi bị thay đổi. |
| 10 | [4.4 Forward Secrecy, Resumption, and Connection Closure](Report.md#44-forward-secrecy-resumption-and-connection-closure) | **Bảng 4.2** phân biệt các cơ chế khôi phục phiên. Liên hệ bí mật chuyển tiếp với khóa tạm thời và rủi ro phát lại dữ liệu 0-RTT với biểu mẫu đăng nhập. Kết thúc bằng `close_notify`. |

### 5. Applications, Advantages, and Limitations — Trang 11–13

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 11 | [5.1 TLS in Web, Email, VPN, and API Services](Report.md#51-tls-in-web-email-vpn-and-api-services) | **Bảng 5.1** so sánh vị trí sử dụng TLS trong web, email, VPN và API. **Hình 5.1 và 5.1b** phân biệt xác thực máy chủ với mTLS. Chỉ triển khai ví dụ web. |
| 12 | [5.2 HTTP vs. HTTPS: Advantages, Costs, and Limitations](Report.md#52-http-vs-https-advantages-costs-and-limitations) | **Bảng 5.2** so sánh dữ liệu còn nhìn thấy và chi phí thiết lập kết nối. **Hình 5.2** chỉ rõ HTTPS kết thúc tại Nginx và chặng nội bộ đến Flask dùng HTTP. |
| 13 | [5.3 Security Risks and Deployment Practices](Report.md#53-security-risks-and-deployment-practices) | **Bảng 5.3** ghép từng rủi ro với biện pháp kiểm soát. Giải thích vì sao chính sách HSTS đã lưu có thể làm sai phép so sánh HTTP với HTTPS. |

## Part II. Practical Implementation — Trang 14–25 · 12 trang

### 6. Experimental Design and Evaluation — Trang 14

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 14 | [6.1 What each stage can establish](Report.md#61-what-each-stage-can-establish) · [6.2 Interpreting observations](Report.md#62-interpreting-observations) · [6.3 Reporting the outcome](Report.md#63-reporting-the-outcome) | **Bảng 6.1** ghép sáu giai đoạn với công cụ, câu hỏi và bằng chứng cần lưu; quy tắc diễn giải kết quả và ghi nhận *inconclusive*. |

### 7. Website Implementation and HTTPS Configuration — Trang 15–19

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 15 | [7.1 Lab Architecture and Scope](Report.md#71-lab-architecture-and-scope) | **Hình 7.1** vẽ hai container Nginx và Flask trong Docker Compose. Ghi rõ cổng chỉ mở trên loopback, chặng HTTP nội bộ và vị trí quan sát lưu lượng phía trình duyệt. |
| 16 | [7.2 Sample Website and Test Data](Report.md#72-sample-website-and-test-data) | **Hình 7.2** ghép hai màn hình trình duyệt Guest (`obs01_01`, `obs01_02`) với dữ liệu giả lập `sample01`. |
| 17 | [7.3 Self-Signed Certificate Generation](Report.md#73-self-signed-certificate-generation) | **Bảng 7.1** ghi SAN, thời hạn, serial và dấu vân tay SHA-256 `a306cf77...4746d1`; lệnh OpenSSL `req` đặt ở Appendix A (Listing A.1). |
| 18 | [7.4 HTTPS Configuration in Nginx](Report.md#74-https-configuration-in-nginx) | Tóm tắt cấu hình và **Hình 7.3** mô tả định tuyến HTTP/HTTPS, lọc `Host`, gỡ cookie trên HTTP; cấu hình `portal.conf` đặt ở Appendix A (Listing A.2). |
| 19 | [7.5 Deployment and Readiness](Report.md#75-deployment-and-readiness) · [7.6 Experimental Controls](Report.md#76-experimental-controls) | **Bảng 7.2** ghi phiên bản phần mềm, trạng thái container và kết quả offline; **Hình 7.4** mô tả quy trình 6 giai đoạn và kiểm soát thực nghiệm. |

### 8. Demonstration and Evaluation — Trang 20–24

| Trang | Mục | Nội dung và minh họa |
|:---:|---|---|
| 20 | [8.1 Certificate and Connection Verification](Report.md#81-certificate-and-connection-verification) | **Bảng 8.1** đặt kết quả OpenSSL `3.6.3` cạnh ba dự đoán ở Bảng 3.3 cùng `TLS-01/02/03/06`. |
| 21 | [8.2 HTTP and HTTPS Traffic Analysis](Report.md#82-http-and-https-traffic-analysis) | **Hình 8.1** đặt hai ảnh Wireshark chính (`obs01_03b` đã che cookie và `obs01_08` luồng `stream 21`) đối chứng HTTP Frame `341` với TLS 1.3. |
| 22 | [8.3 TLS Handshake Analysis](Report.md#83-tls-handshake-analysis) | **Hình 8.2** (`obs01_06`) đối chiếu `15` khung `Server Hello` TLS 1.3 với Hình 4.2 (khung `Client Hello` Frame `250` đã có ở Hình 8.1). |
| 23 | [8.4 Baseline Security Assessment](Report.md#84-baseline-security-assessment) · [8.5 Nginx Hardening](Report.md#85-nginx-hardening) | **Bảng 8.2** tổng hợp `testssl.sh 3.2.5` (Grade `T`, không lỗ hổng TLS). **Bảng 8.3** ghi quyết định đóng cổng `1001` và khuyến nghị production. |
| 24 | [8.6 Before-and-After Evaluation](Report.md#86-before-and-after-evaluation) · [8.7 Discussion and Limitations](Report.md#87-discussion-and-limitations) | **Bảng 8.4** đối chiếu trước/sau cùng `INFRA-01/02`, tài nguyên, `LOG-01` và `manifest.sha256` (`30/30 OK`); trả lời 3 câu hỏi mục 1.2 và giới hạn. |

## 9. Conclusion — Trang 25

| Mục | Nội dung |
|---|---|
| [9.1 Summary of Findings](Report.md#91-summary-of-findings) | Tóm tắt cách trình duyệt xác minh Nginx, cách TLS bảo vệ biểu mẫu và nơi dữ liệu trở lại dạng rõ. |
| [9.2 Achievement of Project Objectives](Report.md#92-achievement-of-project-objectives) | **Bảng 9.1** đối chiếu từng mục tiêu ở mục 1.2 với bằng chứng Chương 8. |
| [9.3 Limitations and Future Improvements](Report.md#93-limitations-and-future-improvements) | Giải thích giới hạn tin cậy cục bộ và điều kiện cần thay đổi khi đưa website ra Internet. |

## References, Glossary & Appendix — Ngoài 25 trang

- **References** — Dùng [danh mục tài liệu tham khảo](Report.md#references) chung cho toàn báo cáo.
- **Glossary** — Bảng thuật ngữ ngắn gọn trong [Report.md#glossary](Report.md#glossary) và tệp rời [Glossary.md](Glossary.md).
- **Appendix A** — Lệnh OpenSSL `req` và cấu hình Nginx `portal.conf` trong [Report.md#appendix-a-commands-and-configuration-listings](Report.md#appendix-a-commands-and-configuration-listings). Đánh số theo lần xuất hiện đầu tiên và dùng lại số khi dẫn cùng nguồn. Ghi tác giả hoặc tổ chức, tên tài liệu, năm xuất bản, số hiệu tiêu chuẩn nếu có và URL trực tiếp.

## Quy ước biên tập

- Dùng Cambria 11 pt cho thân bài tiếng Anh khi dàn trang theo mẫu Pentest. Cập nhật mục lục sau khi chèn hình và bảng.
- Đánh số hình và bảng riêng theo chương. Mỗi hình có văn bản thay thế và chú thích. Ảnh Wireshark cần ghi rõ chặng mạng và số khung tin.
- Giữ thứ tự sáu giai đoạn của Bảng 6.1. Mục 7.1–7.6 trình bày *Implementation*, 8.1 *Verification*, 8.2–8.3 *Traffic Analysis*, 8.4 *Security Assessment*, 8.5 *Hardening* và 8.6–8.7 *Evaluation*.
- Chỉ điền Bảng 8.1–8.4 khi có dữ liệu thực nghiệm. Che mật khẩu, cookie phiên và thông tin nhạy cảm trong bản trích dẫn. Lưu riêng bằng chứng gốc.
