# Dàn Ý 15 Slide Nội Dung — Web Security: SSL/TLS & HTTPS Self-Signed Lab

Nguồn: [Web Security Report (Google Doc)](https://docs.google.com/document/d/1wY6nmOfW95RQ3uJ4-5sUK3algzc7YeaDlpuAE_N9D-Q/edit?tab=t.0) • Lượt bằng chứng `20261228T180654Z` • **15 slide nội dung** (không tính slide chào và slide kết thúc).

| Màu | Mã gợi ý | Quy ước dùng xuyên suốt |
|---|---|---|
| **Red** | `#DC2626` (nền `#FEF2F2`) | HTTP `:1001`, lộ dữ liệu, từ chối cert/lỗi kỳ vọng, `Before (compare)`, giao thức cũ bị tắt |
| **Green** | `#16A34A` (nền `#F0FDF4`) | HTTPS `:1000`, TLS 1.3, AEAD, `PASS`, `After (HTTPS-only)` |
| **Amber** | `#D97706` (nền `#FFFBEB`) | Giới hạn đặc thù lab (`Grade T` self-signed, thiếu CRL/OCSP/HSTS, chặng HTTP nội bộ) |
| **Dark Navy** | `#1E293B` | Header bảng, thẻ thông số, khối tóm tắt |

---

## Part I — SSL/TLS Protocol: Architecture, Operation & Applications (Slide 01–07)

### Slide 01 — Does Masking a Password Protect a Web Login?

**Bố cục & Trực quan:** Trái: khung mockup `/login` (`••••••`) + hộp câu hỏi màu đậm; Phải: 3 thẻ mục tiêu đánh số `1–3`.  
**Nội dung trên slide:**
- Question box: *"Password dots hide characters on screen — who can still read them over HTTP?"*
- Objective 1: **Study SSL/TLS** — architecture, operation, and real-world applications.
- Objective 2: **Build HTTPS Website** — local `Nginx` + `Flask` lab with a **self-signed certificate**.
- Objective 3: **Verify Experimentally** — Self-signed Trust & SAN · **Red HTTP vs. Green HTTPS** · Server TLS Policy.

**Điểm nhấn khi nói:** Dấu `•••` chỉ che mắt người đứng sau, còn toàn bộ bài sẽ kiểm chứng 3 mục tiêu trên bằng thực đo.

---

### Slide 02 — SSL/TLS Architecture: Security Goals, Evolution & Network Stack

**Bố cục & Trực quan:** Trái: `research/images/tls-network-stack.svg` + 3 mục tiêu; Phải: thanh tiến hóa ngang **Đỏ → Xanh** + 4 thẻ thành phần giao thức.  
**Nội dung trên slide:**
- 3 Goals: **Server Authentication** · **Confidentiality** · **Integrity** *(handshake protected too)*.
- Evolution: `SSL 2.0/3.0 Prohibited (2011/2015)` → `TLS 1.0/1.1 Deprecated (2021)` → `TLS 1.2 Supported` → `TLS 1.3 Preferred (RFC 9846)`.
- 4 Components: `Record` · `Handshake` · `Alert (close_notify)` · `CCS` *(key switch in 1.2; dummy in 1.3)*.
- Note: `DTLS` protects UDP; `QUIC / HTTP/3` uses TLS 1.3 handshake with its own packet protection.

**Điểm nhấn khi nói:** HTTPS là HTTP chạy trên lớp bản ghi TLS; thấy `CCS` hay nhãn `Application Data` không tự cho biết phiên bản TLS.

---

### Slide 03 — Cryptography & Cipher Suites in TLS

**Bố cục & Trực quan:** Nửa trên: sơ đồ lai 1 dòng (*Asymmetric Handshake → Symmetric AEAD Data*) + bảng 4 nhóm mật mã gọn; Nửa dưới: tách khối màu so sánh tên cipher suite TLS 1.2 vs. TLS 1.3.  
**Nội dung trên slide:**
- Roles: `ECDHE` (ephemeral key agreement) · `RSA / ECC` (signatures; no RSA key transport per RFC 10015) · `SHA-256/384`, `HMAC`, `HKDF` (transcript & key derivation) · `AES-GCM`, `ChaCha20-Poly1305` (AEAD).
- Suite name anatomy:
  - **TLS 1.2:** `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256` *(key exchange + signature + AEAD + PRF bundled)*.
  - **TLS 1.3:** `TLS_AES_128_GCM_SHA256` *(AEAD + HKDF hash only; key exchange & signature negotiated separately)*.

**Điểm nhấn khi nói:** Cùng một tên bộ mã TLS 1.3 có thể chạy với cả RSA lẫn ECDSA và không ghi sẵn thuật toán trao đổi khóa.

---

### Slide 04 — PKI, X.509 Validation & Self-Signed Trust Models

**Bố cục & Trực quan:** Trái: `research/images/certificate-chain.svg` + 5 điều kiện X.509; Phải: bảng 3 mô hình tin cậy + hộp cảnh báo **Đỏ** về chứng chỉ tự ký.  
**Nội dung trên slide:**
- X.509 Checks: Signature chain · `notBefore`/`notAfter` · `Basic Constraints` (`CA:FALSE`, `keyCertSign`) & `EKU=serverAuth` · Exact **SAN** match *(CN alone insufficient)* · Revocation (`CRL` / `OCSP`).
- Trust Models:

  | Model | Trust Basis | Typical Use |
  |---|---|---|
  | **Self-Signed** | Direct cert pinning | Local lab |
  | **Internal CA** | Managed org root | Intranet |
  | **Public CA** | OS / browser root store | Public web |

- Warning box (**Red**): A valid self-signature proves nothing to an independent browser → triggers a **Red trust warning** even over TLS 1.3 unless explicitly pinned.

**Điểm nhấn khi nói:** Mã hóa mạnh và chứng chỉ đáng tin là hai việc độc lập — tự ký bắt buộc phải ghim (pin) dấu vân tay SHA-256.

---

### Slide 05 — TLS Connection Lifecycle: TLS 1.2 vs. TLS 1.3 Handshake

**Bố cục & Trực quan:** Nửa trên: đặt song song `research/images/tls12-handshake.svg` (2-RTT) và `research/images/tls13-handshake.svg` (1-RTT); Nửa dưới: bảng đối chiếu 3 dòng gọn.  
**Nội dung trên slide:**

| Feature | TLS 1.2 | TLS 1.3 |
|---|---|---|
| First HTTP request | After 2 RTTs | **After 1 RTT** (`key_share` in `ClientHello`) |
| Server certificate | Sent in plaintext | **Encrypted right after `ServerHello`** |
| Key activation | After each side sends `CCS` | Automatic after `ServerHello` *(dummy `CCS`)* |

**Điểm nhấn khi nói:** Việc TLS 1.3 mã hóa chứng chỉ ngay sau `ServerHello` giải thích vì sao Wireshark không thấy chứng chỉ dạng rõ.

---

### Slide 06 — Key Derivation, AEAD Records, Forward Secrecy & Resumption

**Bố cục & Trực quan:** Trái: `research/images/tls13-record.svg`; Phải: 4 thẻ gọn (*AEAD Record & Keys*, *PFS*, *Resumption*, *0-RTT & Closure*).  
**Nội dung trên slide:**
- **AEAD Record & Keys:** Separate read/write keys per direction (PRF in 1.2, 3-stage HKDF in 1.3); `nonce = IV XOR sequence_number`; tampered record → fatal `bad_record_mac`.
- **Forward Secrecy (PFS):** Ephemeral `ECDHE` keys discarded after handshake → future key leak cannot decrypt past sessions.
- **Session Resumption:** TLS 1.2 `Session ID` / `Session Ticket`; TLS 1.3 `PSK` *(+ fresh ECDHE preserves FS)*.
- **0-RTT & Closure:** 0-RTT early data is replayable *(lab sets `ssl_early_data off`)*; clean shutdown via `close_notify`.

**Điểm nhấn khi nói:** Tắt `ssl_early_data` giúp tránh rủi ro gửi lặp biểu mẫu đăng nhập qua 0-RTT.

---

### Slide 07 — TLS Applications, HTTP vs. HTTPS & Common Security Risks

**Bố cục & Trực quan:** Trái: 4 ứng dụng (Web · Email · OpenVPN · Internal API + ảnh nhỏ `fig04_one_way_tls.png`, `fig05_mutual_tls.png`) & `reverse-proxy.svg` tô **Xanh** (`Browser ⇄ Nginx`) vs. **Cam** (`Nginx ⇄ Flask`); Phải: bảng 4 nhóm rủi ro → phòng thủ.  
**Nội dung trên slide:**
- **Boundary & Metadata:** TLS protects `Browser ⇄ Nginx` (+1/+2 RTT on new TCP); internal `Nginx → Flask` uses HTTP; IP, size, timing & DNS/SNI remain visible.
- **Risks → Controls:**
  - `MITM` → Verify chain, dates & SAN
  - `SSL Stripping` → HTTPS + HSTS
  - `Downgrade / POODLE / BEAST` → TLS 1.2/1.3 + AEAD only
  - `Heartbleed` → Patch OpenSSL & rotate keys

**Điểm nhấn khi nói:** Ổ khóa xanh chỉ bảo vệ chặng từ trình duyệt tới proxy, không tự động mã hóa chặng nội bộ tới backend.

---

## Part II — Sample HTTPS Website Setup, Live Demo & Results (Slide 08–15)

### Slide 08 — Sample HTTPS Website Architecture & Self-Signed Cert Setup

**Bố cục & Trực quan:** Trái: sơ đồ kiến trúc `websecapp-tls` vẽ từ Hình 7.1 (**Đỏ `:1001`** / **Xanh `:1000`** / **Cam `backend:8000`**); Phải: 2 thẻ cấu hình ngắn (*Self-Signed Cert* & *Nginx Policy*).  
**Nội dung trên slide:**
- Architecture: `Chrome Guest → Npcap Loopback (127.0.0.1)` → **HTTP `:1001` (RED, compare)** & **HTTPS `:1000` (GREEN)** → `Nginx 1.30` → `backend:8000` → `Flask 3.1.3` (`read_only`, `cap_drop: ALL`).
- **Self-Signed Cert (`openssl req`):** RSA-3072 · SHA-256 · 30 days · `CN=localhost` · `SAN: DNS:localhost` *(no IP)* · `CA:FALSE` · `serverAuth` · SHA-256 `a306cf77...4746d1`.
- **Nginx (`portal.conf`):** `TLSv1.2 TLSv1.3` · ECDHE-RSA-AES-GCM · `ssl_early_data off` · `ssl_session_tickets off` · `Host != localhost → 421` · strip `Cookie` on HTTP.

**Điểm nhấn khi nói:** Cả hai cổng dùng chung backend Flask và cùng một chứng chỉ để tách bạch hoàn toàn ảnh hưởng của giao thức.

---

### Slide 09 — Live Demo: Side-by-Side HTTP (Red) vs. HTTPS (Green)

**Bố cục & Trực quan:** Slide riêng chiếu Demo — 4 thẻ bước ngang đánh số lớn (**1 → 4**) mã màu **Đỏ / Xanh** + thanh gợi ý quan sát ở đáy.  
**Nội dung trên slide:**
1. **Launch Compare Mode** — `sh start-web.sh compare` (`:1001` HTTP & `:1000` HTTPS healthy).
2. **Sign In on Red Tab (`http://localhost:1001/demo/login`)** — `sample01` → Red badge, no session, cleartext visible in Wireshark (`tcp.port == 1001`).
3. **Sign In on Green Tab (`https://localhost:1000/demo/login`)** — `sample01` → Green session (`303→200`), encrypted records in Wireshark (`tcp.port == 1000`).
4. **Switch to HTTPS-Only** — `sh start-web.sh start` (`:1001` closed; `:1000` + protected `/login` active).
- Bottom cue: *"Watch 3 things: Red vs. Green badge · Session cookie · Wireshark payload."*

**Điểm nhấn khi nói:** Mời thầy cô theo dõi trực tiếp 3 tín hiệu trên khi nhóm thao tác hai tab cạnh nhau.

---

### Slide 10 — Browser Comparison: Red HTTP vs. Green HTTPS

**Bố cục & Trực quan:** Chia đôi **50/50 ĐỎ (Trái) vs. XANH (Phải)** với `obs01_01` và `obs01_02` + bảng 3 dòng ở đáy.  
**Nội dung trên slide:**

| Check | RED — HTTP (`:1001`) | GREEN — HTTPS (`:1000`) |
|---|---|---|
| Badge | `HTTP Plaintext · Unencrypted` | `HTTPS · TLS 1.3` |
| Response | `POST → 200 OK` | CSRF verified → `303 → /demo/timetable (200)` |
| Session | **No session created** (`Set-Cookie` hidden) | **Demo session active** (`__Host-tls-portal`) |

**Điểm nhấn khi nói:** Cùng tài khoản mẫu `sample01`, nhưng chỉ HTTPS kiểm tra CSRF và cấp cookie phiên an toàn.

---

### Slide 11 — Wireshark Comparison: Plaintext Leak (Red) vs. Encrypted Traffic (Green)

**Bố cục & Trực quan:** Chia đôi **50/50 ĐỎ (Trái) vs. XANH (Phải)** với `obs01_03b` và `obs01_08` + thanh số liệu ở đáy.  
**Nội dung trên slide:**
- **RED — HTTP (Frame 341, Stream 9):** `student_id=sample01` & `password=LAB-C188F268` fully readable in cleartext.
- **GREEN — HTTPS (Stream 21, Frames 396–402):** **86** encrypted TLS records (`opaque_type == 23`), **0** cleartext hits.
- Bottom strip: `537 frames · 0 dropped · No SSLKEYLOGFILE · Cross-port cookie (1000→1001) stripped by Nginx before Flask.`

**Điểm nhấn khi nói:** Đặt hai ảnh Wireshark cạnh nhau là thấy ngay HTTP lộ nguyên văn, còn HTTPS chỉ hiển thị bản ghi mã hóa.

---

### Slide 12 — TLS 1.3 Handshake Observed on the Wire

**Bố cục & Trực quan:** Trái (60%): `obs01_06` (ghép nhỏ `obs01_05`); Phải (40%): KPI lớn + 2 thẻ giải thích ngắn.  
**Nội dung trên slide:**
- Big KPI: **`15 / 15`** Chrome connections = **TLS 1.3 (`0x0304`)**
- Card 1 (**Confirms Slide 05 Theory**): `ClientHello (250)` → `ServerHello (260)` → encrypted `Application Data` *(server cert hidden from Wireshark; visible to active OpenSSL peer)*.
- Card 2 (**Client Cipher Preference**): Chrome selected `TLS_AES_128_GCM_SHA256`; OpenSSL 3.6.3 selected `TLS_AES_256_GCM_SHA384`.

**Điểm nhấn khi nói:** Kết quả bắt gói thực tế khớp đúng luồng lý thuyết 1-RTT ở Slide 05.

---

### Slide 13 — Self-Signed Verification Matrix (OpenSSL 3.6.3)

**Bố cục & Trực quan:** Bảng *traffic-light* 6 dòng (tô màu **Đỏ / Xanh** cột trạng thái) + thanh lưu ý màu cam ở đáy.  
**Nội dung trên slide:**

| Case | Condition | Observed Result | Verdict |
|:---:|---|---|---|
| `V1` | No CA, `localhost` | **RED** Rejected (`num=18`, self-signed) | **PASS** |
| `V2a` | Pinned cert, `localhost`, TLS 1.2 | **GREEN** OK (`ECDHE-RSA-AES256-GCM-SHA384`, `X25519`) | **PASS** |
| `V2b` | Pinned cert, `localhost`, TLS 1.3 | **GREEN** OK (`TLS_AES_256_GCM_SHA384`, `X25519MLKEM768`) | **PASS** |
| `V3` | Pinned cert, IP `127.0.0.1` | **RED** Rejected (`num=64`, SAN mismatch) | **PASS** |
| `TLS-03/01` | `-attime ±1s` outside validity | **RED** Rejected (`error 9 / 10`) | **PASS** |
| `TLS-02/06` | Wrong key & Container restart | `SSLError` caught · SHA-256 unchanged | **PASS** |

- Bottom amber strip: *"Caught OpenSSL 4.1.0 SHA-256 bug when combining `-ext` and `-fingerprint`; OpenSSL 3.6.3 matched Python DER & `testssl.sh` (64/64 hex)."*

**Điểm nhấn khi nói:** Muốn kết nối tự ký báo xanh phải thỏa đồng thời cả **pinning gốc** lẫn **khớp SAN**.

---

### Slide 14 — Server TLS Policy, Before/After & Verification Summary

**Bố cục & Trực quan:** Chia đôi Trái/Phải — Trái: bảng **Before (Đỏ `compare`) vs. After (Xanh `start`)**; Phải: **Biểu đồ cột ngang 100% Pass** (5 thanh xanh lá).  
**Nội dung trên slide:**

| Item | RED — Before (`compare`) | GREEN — After (`start`) |
|---|---|---|
| Published Ports | `1000 & 1001` | **`1000` only (HTTPS)** |
| HTTP `:1001` | `/demo/login → 200` | **Closed (`False`)** |
| `testssl.sh 3.2.5` (54s) | `TLS 1.2/1.3 · 5 FS AEAD (X25519MLKEM768) · 16/16 clean` | **`Grade T`** *(self-signed only)* |
| Security Headers | `nosniff`, `CSP`, `no-referrer`, `no-store` | `HSTS` deferred for lab |

- Right 100% Pass Horizontal Bar Chart data:
  - `pytest (Unit & Config)`: **45 / 45 (100%)**
  - `manifest.sha256` (Evidence Integrity): **30 / 30 (100%)**
  - `testssl.sh` Vulnerability Checks: **16 / 16 (100%)**
  - `OpenSSL` Trust, SAN & Boundary Checks: **8 / 8 (100%)**
  - `Ops & Load (20/20 GET, 5KB→413, LOG-01: 0 leaks)`: **100% Pass**

**Điểm nhấn khi nói:** `Grade T` chỉ do chứng chỉ tự ký; đóng cổng `1001` loại bỏ hoàn toàn đường HTTP thuần và 100% kiểm thử đều đạt.

---

### Slide 15 — Summary, Self-Signed Limitations & Production Roadmap

**Bố cục & Trực quan:** **3 dải ngang xếp chồng** (Xanh — Xanh đậm — Cam), mỗi dải đúng 3 gạch đầu dòng ngắn.  
**Nội dung trên slide:**
- **Band 1 — Objectives Achieved *(Green)*:**
  - Verified self-signed trust requires both SHA-256 pinning and exact SAN (`DNS:localhost`).
  - Proved HTTP exposes credentials (Frame 341) while HTTPS encrypts all 86 records with 0 leaks.
  - Confirmed clean TLS 1.2/1.3 AEAD policy (16/16 vulns clean) and 30/30 `manifest.sha256` OK.
- **Band 2 — Lab & Self-Signed Limitations *(Dark Navy)*:**
  - Self-signed cert requires manual pinning (`Grade T`, no CRL/OCSP, HSTS off).
  - Internal `Nginx → Flask` hop runs plain HTTP on the Docker bridge network.
  - Single-worker in-memory sessions (reset on restart; `INFRA-01` 10s timeout on portal stop).
- **Band 3 — Path to Production *(Amber)*:**
  - Deploy a Public CA certificate with auto-renewal, HSTS, CAA, and OCSP stapling.
  - Encrypt `Nginx → Flask` with TLS/mTLS and store sessions in Redis/PostgreSQL.
  - Run `testssl.sh` in CI to catch TLS configuration drift before release.

**Điểm nhấn khi nói:** Khép lại cả 3 mục tiêu từ Slide 01, minh bạch giới hạn của mô hình tự ký và chốt 3 bước lên Production.

---

## Phụ lục ngắn — Ảnh/SVG sẵn có & Biểu đồ tự vẽ

*(Đường dẫn tương đối từ `Docs/websecapp/`)*

| Slide | Tệp ảnh/SVG sẵn có | Slide | Tệp ảnh/SVG sẵn có |
|:---:|---|:---:|---|
| 02 | `research/images/tls-network-stack.svg` | 07 | `research/images/reverse-proxy.svg` |
| 04 | `research/images/certificate-chain.svg` | 10 | `../../images/obs01_01_browser_http_demo_login_200.jpg` |
| 05 | `research/images/tls12-handshake.svg` | 10 | `../../images/obs01_02_browser_https_demo_login_303_200.jpg` |
| 05 | `research/images/tls13-handshake.svg` | 11 | `../../images/obs01_03b_wireshark_http_post_frame341_body_redacted.png` |
| 06 | `research/images/tls13-record.svg` | 11 | `../../images/obs01_08_wireshark_tls13_stream21_signin.jpg` |
| 07 | `research/SSL-TLS-Applications-Security/images/fig04_one_way_tls.png` | 12 | `../../images/obs01_05_wireshark_tls_client_hello.jpg` |
| 07 | `research/SSL-TLS-Applications-Security/images/fig05_mutual_tls.png` | 12 | `../../images/obs01_06_wireshark_tls_server_hello.jpg` |

- **2 hình cần tự vẽ bằng PowerPoint / Google Slides / Canva:** Sơ đồ kiến trúc `websecapp-tls` (`Slide 08`) và Biểu đồ cột ngang 100% Pass (`Slide 14`).
