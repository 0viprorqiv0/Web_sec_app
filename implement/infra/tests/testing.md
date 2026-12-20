# Giai đoạn 4 — Kiểm thử và đánh giá Student Portal

Dùng [thiết kế hệ thống, mục 7.1](../../System-Design.md) làm căn cứ nghiệm thu. Chọn phần phù hợp với công việc của bạn.

| Cần làm | Mở phần | Cách ghi nhận |
|---|---|---|
| Thao tác trên Chrome hoặc Edge | [Hướng dẫn thủ công](#thu-cong) | Dùng WSL 2 cho các lệnh, không cần pytest |
| Chạy bộ ca gốc | [Danh mục 34 ca](#ca-goc) | Sao chép [Test-Run.csv](Test-Run.csv) và ghi theo mã F01, TLS01, HA01… |
| Đánh giá kiến trúc và nghiệp vụ | [Phiếu 58 ca](#mo-rong) | Ghi trực tiếp vào bản sao các bảng có mã ARC-01, TLS-01, HA-01… |
| Đối chiếu dữ liệu và chạy tự động | [Lệnh đối chiếu](#doi-chieu) · [Pytest](#pytest) | Lưu bằng chứng theo mã ca và lượt chạy |
| Tổng hợp báo cáo | [Bảy tiêu chí](#nghiem-thu) · [Phiếu đo](#phieu-do) · [Tổng kết](#tong-ket) | Đánh giá từng tiêu chí theo bằng chứng thực tế |

**Hai bộ mã có nội dung giao nhau.** Không cộng 34 và 58 để tính tổng số ca độc lập. Ví dụ TLS01 kiểm tra chuyển hướng, còn TLS-01 đối chiếu chứng chỉ. Ghi nguyên mã, kể cả dấu gạch nối. Với mã nghiệm thu trùng mã ca, ghi thêm tiền tố “Thiết kế” hoặc “Phiếu 58” trong tên bằng chứng.

## Chuẩn bị một lượt chạy

| Thông tin | Ghi trước khi chạy |
|---|---|
| Mã lượt, người thực hiện, ngày giờ và múi giờ | … |
| Phiên bản mã nguồn, thay đổi riêng của bản WSL | … |
| Tên dự án Compose, chế độ, URL | … |
| Trình duyệt, phiên bản, hệ điều hành | … |
| Bộ dữ liệu ban đầu, nơi lưu bằng chứng | … |

1. Tạo bản sao phiếu cho mỗi lượt. Ghi đúng dự án Docker, chẳng hạn `campuslocal` cho bản WSL đang dùng. Xem [hướng dẫn vận hành](../README.md) và [hướng dẫn thao tác](#thu-cong). Dùng bản lab riêng cho các ca thay đổi trạng thái dịch vụ hoặc dữ liệu.
2. Mở [trang đăng nhập](https://localhost/login). Dùng ba hồ sơ trình duyệt tách biệt A (`SV001`), B (`SV002`) và C (`ADMIN`). Hai cửa sổ ẩn danh cùng trình duyệt có thể dùng chung phiên.
3. Ghi lịch và sĩ số ban đầu. Với dữ liệu mẫu mới, A có IT101, B có IT205, IT303 còn một chỗ. Nếu dữ liệu khác, ghi rõ và chuẩn bị bộ mẫu riêng cho ca phụ thuộc. Không đặt lại dữ liệu đang sử dụng.
4. Trong DevTools → Network, bật **Preserve log** để giữ các bước chuyển hướng. Chỉ lưu trường cần thiết. Che thông tin cá nhân, mật khẩu, cookie, mã phiên và khóa riêng. Không đưa nhật ký thô vào Git.

**Cách ghi phiếu.** Thay “Chưa chạy” bằng “Đạt”, “Không đạt” hoặc “Bị chặn”. Ghi quan sát thực tế và tên bằng chứng vào cột cuối, ví dụ tên tệp `LB-02-01.png`. Với ca bị chặn, ghi điều kiện còn thiếu. Chỉ đánh dấu Đạt khi có bằng chứng cho toàn bộ điều kiện. P0 là nhóm ưu tiên nghiệm thu, P1 là nhóm bổ sung. Bộ gốc còn có P2 cho trình bày. Mọi tiêu chí trong mục 7.1 vẫn cần đối chiếu, kể cả REC-02.

**Thứ tự cho phiếu 58 ca.** Chạy ARC, TLS, WEB, LB và MTLS trước. Mở ADM-04 trước STU-05 để quan sát cập nhật. Thực hiện DATA-01 sau khi kiểm tra IT303 vẫn còn đúng một chỗ. Dành HA và REC cho cuối lượt, sau khi lưu dữ liệu cần đối chiếu.

<a id="nghiem-thu"></a>

## Bảy tiêu chí nghiệm thu

| Mã thiết kế | Bằng chứng cần có | Ca gốc (CSV) | Phiếu 58 ca | Trạng thái |
|---|---|---|---|---|
| WS-01 | Lịch đúng và bản ghi phục vụ thành công ở cả hai nhánh | F01, F08, HA01, HA05 | WEB-02, STU-01, STU-04, LB-02 | Chưa chạy |
| WS-02 | Ba kết quả xác minh, cùng dấu vân tay | TLS02–TLS04, TLS07 | TLS-01 đến TLS-06 | Chưa chạy |
| WS-03 | Cùng dữ liệu mẫu qua hai giao thức và giải thích phạm vi bảo vệ | TLS05 | WEB-04 | Chưa chạy |
| HA-01 | Thời gian chuyển nhánh và phiên còn hiệu lực | HA02–HA06, HA08 | HA-01 đến HA-05 | Chưa chạy |
| DATA-01 | Hai kết quả đăng ký và sĩ số cuối | DB01, DB04 | DATA-01, DATA-05 | Chưa chạy |
| DATA-02 | Ghi thành công, mất phản hồi, gửi lại và nhận đúng biên nhận cũ | DB02, mới bao phủ phần gửi lại | DATA-02 | Chưa chạy |
| DATA-03 | Bản phục hồi khớp dữ liệu và không giữ phiên cũ | DB05 | REC-02 | Chưa chạy |

<a id="thu-cong"></a>

## Hướng dẫn kiểm tra thủ công

**Nếu SV001 đã đăng ký cả ba môn**, bạn vẫn có thể kiểm tra ngay mà không đổi dữ liệu. Mở [thời khóa biểu](https://localhost/timetable), chọn Danh sách và ghi biên nhận IT303, rồi mở **Đăng ký học phần** và so lại biên nhận. Dùng hồ sơ trình duyệt khác đăng nhập SV002. Nếu IT303 thuộc SV001, SV002 phải thấy **Đã hết chỗ** và không có IT303 trong lịch. Ghi kết quả F05 và F04. Để thử tranh chỗ cuối, dùng lab mới ở mục 2.

### 1. Ghi kết quả vào CSV

1. Nhấn **F12 → Network**, bật **Preserve log**, chọn **All**. Bấm vào một dòng để xem **Headers → General → Status Code** và **Response Headers → X-Branch**. Đọc riêng từng dòng khi trang chuyển hướng.
2. Lưu bản sao CSV theo ngày chạy. Nếu Excel hiển thị sai dấu, chọn **Data → From Text/CSV**, chọn UTF-8 và dấu phẩy. Giữ file gốc làm mẫu.

| Cột | Cách ghi |
|---|---|
| Trạng thái | Đạt, Không đạt, Bị chặn hoặc Chưa chạy |
| Kết quả thực tế | Ghi điều đã thấy, gồm mã HTTP, tên nhánh, số chỗ hoặc thời gian nếu có |
| Bằng chứng | Tên ảnh hoặc đoạn nhật ký, ví dụ `F01-login.png` |
| Mã lỗi | Điền mã theo dõi khi phát hiện sai lệch |
| Người chạy, Ngày giờ, Môi trường | Ghi người thực hiện, giờ địa phương, trình duyệt và tên dự án Compose |

Ví dụ minh họa cho F01 — “POST /login trả 303, GET /dashboard trả 200, hiển thị SV001 và IT101 trên portal_b”. Chỉ ghi Đạt sau khi đối chiếu với dữ liệu thực tế. Cắt ảnh để không lộ mật khẩu, cookie, mã phiên hoặc khóa riêng.

### 2. Chọn môi trường

Trong Ubuntu WSL 2, vào thư mục `implement` trên ext4. Ví dụ dưới đây dùng bản `campuslocal`. Nếu dùng bản khác, thay đường dẫn và tên dự án theo kết quả `docker compose ls`. Kiểm tra đúng dự án trước khi tiếp tục.

```bash
cd ~/projects/Web_sec_app-pentest/implement
docker compose ls
original_project=campuslocal
export COMPOSE_PROJECT_NAME="$original_project"
dc() { docker compose -f infra/compose.yaml "$@"; }
dc ps
dc logs --tail 12 lb
```

**Chỉ xem dữ liệu hiện tại** — Nếu sáu dịch vụ đang chạy, db healthy và cả hai nhánh đã UP, chuyển tới mục 3. Bỏ qua các bước ghi đăng ký, dừng dịch vụ và đổi chế độ nếu có người khác đang dùng hệ thống.

**Lab mới.** Cần hai cổng 80 và 443 cho lab riêng. Nếu dự án gốc đang chạy, chỉ tiếp tục khi có thể tạm dừng dự án đó. Giữ nguyên terminal đến mục 9. Nếu cổng đang trống và không có dự án gốc đang chạy, bỏ qua dòng dừng và bước khởi động lại dự án gốc ở mục 9.

```bash
docker compose -p "$original_project" -f infra/compose.yaml stop
export COMPOSE_PROJECT_NAME="campusmanual$(date +%s)"
echo "$COMPOSE_PROJECT_NAME"
dc up -d --build
dc ps
dc logs --tail 12 lb
```

Ghi tên dự án vừa in ra. Kiểm tra tên container bắt đầu bằng `campusmanual`, db healthy và HAProxy đã báo cả hai nhánh UP. Mở hồ sơ trình duyệt mới cho lab này vì địa chỉ localhost trùng với lab trước. Nếu dựng lab lỗi, quay tới mục 9 để mở lại dự án gốc.

Trong [Lệnh đối chiếu](#doi-chieu), tìm **Q1** để xem biên nhận, **Q2** để xem kết nối của hai Portal và **Q3** để xem sĩ số. Chạy các câu lệnh này trong chính terminal trên.

| Lớp | Sức chứa | Đăng ký lúc khởi tạo | Chỗ còn |
|---|---:|---|---:|
| IT101 | 30 | SV001 | 29 |
| IT205 | 25 | SV002 | 24 |
| IT303 | 1 | Chưa có | 1 |

1. Chạy ca chỉ đọc trước, đặc biệt F08. Chạy F07 riêng để tránh bị gián đoạn do chuyển chế độ.
2. Trên lab mới, chạy HA07 trước F03. Chạy F03 với IT205, sau đó UI05. Giữ IT303 cho DB01.
3. Chọn DB01 tự động kèm DB02 hoặc DB01 thủ công kèm UI03. Muốn chạy cả hai cách cần hai bộ dữ liệu mới. Sau đó chạy F04, DB04, DB03 và DB05.
4. Chạy các ca dừng dịch vụ lần lượt trên lab riêng. Chạy TLS05 cuối cùng rồi trả về portal.

### 3. Kiểm tra địa chỉ và chứng chỉ trước khi đăng nhập

**TLS01–TLS04**

1. Mở HTTPS trong hồ sơ chưa tin cậy chứng chỉ lab. Ghi lý do cảnh báo rồi đóng trang. Nếu máy đã tin cậy chứng chỉ, ghi TLS02 là Bị chặn trên máy này, không thay đổi kho tin cậy chung chỉ để tạo cảnh báo.
2. Chạy từng dòng bên dưới. Hai dòng đầu phải trả 308 và chuyển tới `https://localhost/login`. Nếu trình duyệt tự nâng cấp HTTP, dùng kết quả curl để ghi nhận phản hồi của máy chủ.
3. Với cùng chứng chỉ công khai, dòng thứ ba phải trả 200. Dòng cuối phải báo tên không khớp địa chỉ IP. Lỗi thiếu tin cậy ở dòng cuối chưa chứng minh được trường hợp sai tên.

```bash
curl -sS -D - -o /dev/null http://localhost/login
curl -sSI http://localhost/login
curl -sSI --cacert secrets/web/cert.pem https://localhost/login
curl -sSI --cacert secrets/web/cert.pem https://127.0.0.1/login
```

Để tiếp tục trên trình duyệt, dùng hồ sơ lab đã tin cậy bản chứng chỉ công khai theo [hướng dẫn cài đặt](../README.md). Không tính thao tác bỏ qua cảnh báo là xác minh thành công.

### 4. Đăng nhập, xem lịch và đăng xuất

| Mã | Thao tác | Dấu hiệu đạt |
|---|---|---|
| F02 | Ở A, nhập SV001 với mật khẩu mẫu sai `SaiDemo` một lần. | 401, hiện thông báo lỗi chung và vẫn ở trang đăng nhập. |
| F01, F08 | Đăng nhập đúng ở A và B. Đối chiếu mã sinh viên ở góc phải và lịch với Q1. | POST trả 303, trang lịch trả 200. Trên dữ liệu mới A chỉ có IT101, B chỉ có IT205. |
| F05 | A mở danh sách lớp, tải lại hai lần rồi quay về lịch. | IT101 không có nút đăng ký, biên nhận giữ nguyên. |
| F06 | B bấm Đăng xuất rồi gõ lại địa chỉ /timetable. Sau đó đăng nhập lại. | Khi chưa đăng nhập lại, trình duyệt chuyển về /login. |
| F07 | Chạy riêng với lần đăng nhập mới. Đặt hẹn giờ, tải lịch ở phút 29 rồi phút 31. | Phút 29 vẫn có lịch, phút 31 về /login. Không chuyển chế độ hoặc đăng nhập lại giữa hai lần. |

### 5. Đăng ký học phần trên lab mới

**F03, UI05** — A vào **Đăng ký học phần**, kiểm tra IT205 còn 24 chỗ rồi bấm **Đăng ký** và **Xác nhận đăng ký**. Ghi UUID trên trang thành công. Bấm **Xem thời khóa biểu**, kiểm tra IT101 thứ 2 đứng trước IT205 thứ 4. Đối chiếu UUID với Q1 và sĩ số IT205 là 2/25 với Q3.

**DB01, DB02, DB04, F04, UI02, UI03** — Giữ IT303 cho tình huống dưới đây.

1. Cả A và B mở /sections khi IT303 còn 1 chỗ. Chụp hai cửa sổ trước khi bấm.
2. Mở hộp thoại Đăng ký IT303 ở cả hai hồ sơ. Nhờ hai người bấm **Xác nhận đăng ký** gần như cùng lúc. Nếu chỉ có một người, giữ nguyên trang B, bấm A rồi bấm B mà không tải lại. Cách thứ hai kiểm tra trang hiển thị dữ liệu cũ, chưa chứng minh hai giao dịch chạy đồng thời.
3. Xem hai dòng POST /enrollments. Một lượt phải trả 200 kèm biên nhận, lượt còn lại trả 409 và hiện **Lớp đã đầy**. Không giả định trước người thắng.
4. Ngay trên trang thành công, ghi UUID rồi tải lại. Nếu trình duyệt hỏi gửi lại biểu mẫu, xác nhận một lần trên lab thử. Kiểm tra có POST mới, mã 200 và cùng UUID. Nếu không có POST mới, ghi DB02 chưa kiểm chứng. Bước này không mô phỏng mất mạng đúng lúc ghi dữ liệu.
5. Người thắng bấm **Xem thời khóa biểu**, người còn lại bấm **Chọn lớp khác**. Kiểm tra IT303 chỉ xuất hiện trong lịch người thắng. Người còn lại thấy lớp đầy và không thể bấm đăng ký.
6. Chạy Q1 và Q3. IT303 phải có đúng một UUID, sĩ số 1/1. Chụp kết quả cùng hai thông báo. Để kiểm tra đủ ba trạng thái UI02 trên một màn hình, dùng B khi A thắng và B chưa đăng ký IT101. Nếu B thắng, dùng dữ liệu hiện tại đã mô tả ở đầu tài liệu hoặc một lượt lab mới.

**Cách tự động** — Thay cho lượt đăng ký IT303 thủ công, chạy `python3 infra/check.py` một lần trên lab mới. Script đăng nhập cả hai, gửi đồng thời hai yêu cầu, gửi lại yêu cầu của người thắng, đối chiếu UUID rồi đăng xuất cả hai. Kiểm tra đầu ra có cặp 200 và 409 theo thứ tự bất kỳ, tiếp đến 200 và dòng OK kèm UUID. Đăng nhập lại để đối chiếu lịch và sĩ số ở bước 5–6. Script kiểm tra gửi lại sau thành công, chưa mô phỏng ngắt mạng ngay sau commit.

**Sau ca** — Giữ biên nhận để chạy các ca lớp đầy và khôi phục. Nếu script dừng giữa chừng, kiểm tra Q1 trước khi thử lại. Hai lượt bấm tay có thể đến máy chủ nối tiếp nhau, nên dùng script cho phép thử đồng thời.

### 6. Bố cục và mất kết nối

- **UI01** — Nhấn Ctrl+Shift+M trong DevTools, chọn Responsive. Thử lần lượt 360, 768 và 1440 px trên trang đăng nhập, lịch và danh sách lớp. Kiểm tra chữ có dấu, UUID, nút đăng xuất và thanh điều hướng. Ghi riêng kích thước có lỗi tràn ngang hoặc chồng chữ.
- **UI04** — Khi đang xem lịch, vào Network, đổi **No throttling** thành **Offline**, rồi mở danh sách lớp. Ghi lại thông báo thực tế. Chuyển về **No throttling**, tải lại và đối chiếu lịch. Không được có xác nhận đăng ký mới.

### 7. Chuyển nhánh và duy trì phiên

Ghi riêng hai phép đo. HA08 trong CSV tính từ khi lệnh dừng hoàn tất đến ba lần tải lịch thành công liên tiếp. HA-02 và HA-03 trong [phiếu đo](#phieu-do) tính từ khi bắt đầu bảo trì đến kết nối mới thành công đầu tiên.

**HA01, TLS06, TLS08** — Chạy lệnh dưới bốn lần để tạo bốn kết nối mới. Cần thấy cả portal_a và portal_b. Tải lại trình duyệt có thể dùng lại kết nối cũ. Xem nhật ký hai web server để ghi phiên bản TLS, bộ mã và trạng thái. Chạy Q2 để đối chiếu hai danh tính portal_a và portal_b với hai kết nối đã mã hóa.

```bash
curl -sSI --cacert secrets/web/cert.pem https://localhost/login
dc logs --since 2m nginx apache portal_a portal_b
```

**HA02–HA06, HA08, TLS07** — Chỉ thực hiện trên lab riêng. Mỗi lần thử một dịch vụ. Đăng nhập mới, ghi nhánh của POST /login và UUID trong lịch. Để kiểm tra HA05, dừng đúng nhánh vừa phục vụ đăng nhập.

| Dịch vụ dừng | Nhánh còn lại |
|---|---|
| nginx hoặc portal_a | portal_b |
| apache hoặc portal_b | portal_a |

1. Chọn tên dịch vụ, ví dụ `svc=nginx`. Chạy `dc stop "$svc"`. Bắt đầu bấm giờ ngay khi lệnh kết thúc.
2. Tải lại /timetable tới khi có ba lượt liên tiếp trả 200 qua nhánh còn lại, đúng mã sinh viên và UUID cũ. Dừng đồng hồ. Ghi số giây và đối chiếu ngưỡng 10 giây. Nếu sát ngưỡng, ghi rõ sai số do thao tác tay.
3. Khi chỉ còn một máy chủ web phục vụ, mở kết nối mới và xem chứng chỉ trong trình duyệt. Ghi SHA-256. Đối chiếu hai lượt dừng nginx và apache với `openssl x509 -in secrets/web/cert.pem -noout -fingerprint -sha256`.
4. Dù ca đạt hay lỗi, chạy `dc start "$svc"`. Đợi nhật ký lb báo UP, lặp HA01 trước khi đổi tên dịch vụ.

**HA07** — Khi còn một lớp có nút đăng ký, mở sẵn lớp đó và ghi Q1. Chạy `dc stop db`, chờ `dc logs --tail 12 lb` báo cả hai nhánh DOWN. Bấm đăng ký từ trang đang mở. Không được có xác nhận thành công. Chạy ngay `dc start db`, chờ hai nhánh UP và đối chiếu Q1 trước khi thao tác tiếp. Không gửi lại biểu mẫu sau phục hồi.

### 8. Dữ liệu và biểu mẫu đối chứng

- **DB03** — Lưu Q1, chạy `dc restart db`, chờ hai nhánh UP rồi so lại Q1 và lịch. Mỗi mã sinh viên, mã môn và UUID phải giữ nguyên.
- **DB05** — Khi có phiên đang hoạt động và không có người ghi dữ liệu, chạy `sh database/verify-restore.sh`. Đây là bước dùng tiện ích phục hồi có sẵn. Ghi tên DB đích từ dòng Verified và đối chiếu sĩ số với Q3. Script so biên nhận và xác nhận DB đích có 0 phiên. File sao lưu nằm trong secrets.
- **TLS05** — Làm cuối cùng. Ghi Q1, chạy `MODE=demo docker compose -f infra/compose.yaml up -d`. Dùng hồ sơ trống, mở lần lượt http://localhost/login và https://localhost/login. Chỉ gửi mẫu SV-DEMO. Trong Network, kiểm tra hai URL thực tế, cùng nhánh portal_a, hai mã 200, cùng thông báo và không có Set-Cookie. Nếu trình duyệt tự chuyển cả hai sang HTTPS, ghi Bị chặn. Chạy `dc up -d` để về chế độ portal rồi so lại Q1.

### 9. Kết thúc

Nếu đã tạo lab riêng ở mục 2, chạy đoạn dưới trong cùng terminal. Lệnh giữ volume thử và chỉ dừng dự án có tên bắt đầu bằng campusmanual. Nếu biến tên dự án bị mất, đối chiếu `docker compose ls` với tên đã ghi ở mục 2 trước khi tiếp tục.

```bash
case "$COMPOSE_PROJECT_NAME" in
  campusmanual[0-9]*)
    dc down && unset COMPOSE_PROJECT_NAME &&
      docker compose -p "$original_project" -f infra/compose.yaml start
    ;;
  *) echo "Không nhận diện được lab thủ công. Kiểm tra lại tên dự án." ;;
esac
docker compose -p "$original_project" -f infra/compose.yaml ps
```

Kiểm tra sáu dịch vụ chính đã chạy, mở lại trang đăng nhập trên hồ sơ ban đầu, lưu phiếu CSV và ảnh theo mã ca. Với ca chưa đủ điều kiện, ghi rõ bước bị chặn để người sau có thể chạy tiếp.

<a id="ca-goc"></a>

## Danh mục 34 ca

### Chức năng

| ID | Ưu tiên | Tình huống | Điều kiện | Thực hiện | Kết quả mong đợi |
|---|---|---|---|---|---|
| F01 | P0 | Đăng nhập | Hồ sơ A chưa đăng nhập | Mở /login, nhập SV001 và mật khẩu mẫu, bấm Đăng nhập. | POST trả 303 tới /dashboard, trang đích trả 200 và hiện SV001 cùng lịch đúng theo Q1. |
| F02 | P1 | Thông báo lỗi | Hồ sơ mới | Nhập SV001 và giá trị sai cố định SaiDemo một lần, gửi biểu mẫu. | Trang báo “Mã sinh viên hoặc mật khẩu chưa đúng.”, HTTP 401, không mở lịch. |
| F03 | P0 | Đăng ký còn chỗ | Dữ liệu mới, A chưa có IT205 | Ghi số chỗ IT205, bấm Đăng ký rồi xác nhận, ghi UUID rồi mở lịch và danh sách lớp. | Hiện thành công, lịch có IT205 cùng UUID, số chỗ giảm từ 24 xuống 23, Q1 tăng đúng một dòng. |
| F04 | P0 | Lớp đầy | IT303 có một người học | Dùng tài khoản còn lại mở lại /sections và /timetable. | IT303 hiện Đã hết chỗ, không có nút đăng ký cho lớp này và không xuất hiện trong lịch người còn lại. |
| F05 | P1 | Lớp đã đăng ký | A có IT101 | Đối chiếu IT101 ở hai màn hình, tải lại mỗi trang hai lần. | Cùng một UUID, không có nút đăng ký IT101, Q1 không đổi. |
| F06 | P0 | Đăng xuất | A đang xem lịch | Bấm Đăng xuất, sau đó mở lại /timetable từ thanh địa chỉ. | Trở về /login, không hiển thị lịch khi tải lại. |
| F07 | P1 | Hết hạn | Ghi giờ đăng nhập mới của A | Xem lịch ở phút 29 và tải lại ở phút 31, không đăng nhập lại giữa hai lần. | Lần đầu còn lịch, lần sau về /login. Thao tác xem lịch không gia hạn mốc 30 phút. |
| F08 | P0 | Lịch cá nhân | Hai hồ sơ A và B, dữ liệu mới | Mở song song hai lịch, so từng mã lớp và UUID với Q1. | A chỉ có IT101, B chỉ có IT205. Hai UUID khớp đúng sinh viên. |

### HTTPS và kết nối dữ liệu

| ID | Ưu tiên | Tình huống | Điều kiện | Thực hiện | Kết quả mong đợi |
|---|---|---|---|---|---|
| TLS01 | P0 | Chuyển hướng | Chế độ portal | Chạy hai lệnh HTTP ở mục đối chiếu bên dưới. | GET và HEAD đều trả 308 với Location là https://localhost/login. |
| TLS02 | P0 | Chưa tin cậy | Hồ sơ lab mới chưa tin chứng chỉ | Mở https://localhost/login và xem lý do cảnh báo trước khi nhập dữ liệu. | Máy khách báo chứng chỉ tự ký chưa được tin cậy. Ghi nguyên văn lý do. |
| TLS03 | P0 | Đúng tên | Có bản công khai của chứng chỉ web | Chạy lệnh HTTPS với localhost ở mục đối chiếu. | Xác minh thành công, HTTP 200, trang đăng nhập hiển thị. |
| TLS04 | P0 | Địa chỉ IP | Giữ nguyên chứng chỉ như TLS03 | Chạy lệnh HTTPS với 127.0.0.1. | Máy khách báo tên hoặc IP không khớp. Lỗi thiếu tin cậy không đủ để kết luận đạt. |
| TLS05 | P0 | Biểu mẫu đối chứng | Chế độ demo, hồ sơ trống | Theo quy trình demo bên dưới, gửi SV-DEMO một lần trên mỗi giao thức. | Cùng nhánh A, cùng thông báo Đã nhận SV-DEMO, hai mã 200, không phát hành phiên, Q1 không đổi. |
| TLS06 | P1 | Thông số kết nối | Đã mở trang đăng nhập | Ghi thời điểm, mở nhật ký nginx và apache, chọn các dòng của lượt tải trang tương ứng với mã yêu cầu trong nhật ký Portal. | Mỗi nhánh ghi phiên bản TLS 1.2 hoặc 1.3, tên bộ mã và trạng thái. Ghi giá trị quan sát riêng từng nhánh. |
| TLS07 | P0 | Chứng chỉ chung | Kết hợp HA02 và HA03 | Khi chỉ còn một nhánh hoạt động, mở kết nối mới, xem SHA-256 của chứng chỉ trong trình duyệt. Lặp lại với nhánh kia. | Hai dấu vân tay trùng nhau và trùng bản công khai trong secrets/web/cert.pem. |
| TLS08 | P0 | mTLS dữ liệu | Hai nhánh UP | Chờ hai lượt kiểm tra trạng thái, chạy Q2, ghi một dòng cho mỗi vai trò. | Có portal_a và portal_b, ssl=t, client_dn tương ứng /CN=portal_a và /CN=portal_b. Ghi phiên bản thực tế. |

### Cân bằng tải và phục hồi

| ID | Ưu tiên | Tình huống | Điều kiện | Thực hiện | Kết quả mong đợi |
|---|---|---|---|---|---|
| HA01 | P0 | Phân phối kết nối | Hai nhánh UP, không có lượt khác | Chạy lệnh HTTPS localhost bốn lần bằng bốn tiến trình curl, ghi X-Branch. | Có cả portal_a và portal_b, cả bốn phản hồi đều 200. |
| HA02 | P0 | Dừng Nginx | A đang xem lịch | Theo quy trình dừng một dịch vụ với nginx, tải lại lịch trong hồ sơ A. | Lịch và sinh viên giữ nguyên, các kết nối mới ổn định trên portal_b. |
| HA03 | P0 | Dừng Apache | Cả hai nhánh đã phục hồi | Lặp quy trình với apache, tải lại lịch A. | Lịch và sinh viên giữ nguyên, các kết nối mới ổn định trên portal_a. |
| HA04 | P1 | Dừng ứng dụng | Cả hai nhánh UP | Lần lượt thử portal_a rồi portal_b theo quy trình, phục hồi hoàn toàn giữa hai lần. | Mất portal_a thì portal_b phục vụ và ngược lại. Ghi riêng hai kết quả. |
| HA05 | P0 | Giữ phiên | Đăng nhập mới ở A | Ghi X-Branch của POST đăng nhập. Dừng web server tương ứng, mở lịch và danh sách lớp trên cùng hồ sơ. | Không phải nhập lại mật khẩu, đúng mã SV001 và các biên nhận cũ trên nhánh còn lại. |
| HA06 | P1 | Gia nhập lại | Vừa thực hiện HA02 hoặc HA03 | Khởi động lại dịch vụ, đợi log UP, thực hiện HA01. | Cả hai nhánh lại nhận kết nối thành công, không cần khởi động lại lb. |
| HA07 | P1 | DB tạm ngừng | Lab riêng, Q1 đã ghi, A mở sẵn lớp còn chỗ | Dừng db, chờ cả hai nhánh DOWN, thử đăng ký từ trang đang mở. Khởi động lại db, đợi hai nhánh UP và chạy Q1. | Không xác nhận thành công khi DB ngừng. Có thể gặp lỗi kết nối. Sau phục hồi không phát sinh đăng ký cho lượt này. |
| HA08 | P0 | Thời gian chuyển nhánh | Cả hai nhánh UP, lab riêng | Chạy python3 infra/failover.py, ghi nhánh ban đầu, nhánh thay thế và số giây. Kiểm tra lại HA01. | Có ba lượt tải lịch đúng liên tiếp trong tối đa 10 giây tính từ khi lệnh dừng hoàn tất. Script chỉ đo nhánh vừa phục vụ đăng nhập. |

### Dữ liệu

| ID | Ưu tiên | Tình huống | Điều kiện | Thực hiện | Kết quả mong đợi |
|---|---|---|---|---|---|
| DB01 | P0 | Chỗ cuối | IT303 trống, hai hồ sơ | Thực hiện kịch bản chi tiết bên dưới. | Một 200, một 409, duy nhất một dòng IT303 trong Q1. |
| DB02 | P0 | Gửi lại sau thành công | Cùng lượt DB01 tự động | Đọc kết quả lần POST thứ ba của check.py và đối chiếu UUID cuối với Q1. | Trả 200 và đúng UUID cũ, IT303 vẫn chỉ một đăng ký. |
| DB03 | P1 | Lưu bền vững | Đã có biên nhận, lab riêng | Lưu Q1, chạy dc restart db, chờ dịch vụ phục hồi rồi đối chiếu Q1 và lịch. | Toàn bộ cặp sinh viên, học phần và UUID giữ nguyên. |
| DB04 | P0 | Đối chiếu sĩ số | Sau DB01 | Chạy Q3 và so với danh sách lớp của người chưa đăng ký. | Mọi lớp có sĩ số từ 0 đến sức chứa. IT303 là 1/1. Chỗ còn lại bằng sức chứa trừ sĩ số. |
| DB05 | P1 | Phục hồi riêng | Có ít nhất một phiên đang hoạt động, không ai ghi dữ liệu | Chạy sh database/verify-restore.sh. Ghi tên DB đích, kết quả và so sĩ số với Q3. | Script kết thúc mã 0, UUID và chủ sở hữu trùng, DB đích có 0 phiên và cùng sĩ số. DB gốc vẫn phục vụ. |

### Giao diện

| ID | Ưu tiên | Tình huống | Điều kiện | Thực hiện | Kết quả mong đợi |
|---|---|---|---|---|---|
| UI01 | P1 | Bố cục | A đăng nhập | Xem /login trước đăng nhập, sau đó hai trang chính ở 360, 768 và 1440 px. | Không cuộn ngang, UUID nằm trong thẻ, điều hướng và nút bấm không chồng chữ. |
| UI02 | P1 | Trạng thái lớp | A đã lấy chỗ cuối IT303, B chỉ có IT205 | Mở danh sách lớp bằng B nếu B chưa có IT303, đối chiếu từng thẻ. | IT101 còn chỗ và có nút, IT205 hiện biên nhận, IT303 báo hết chỗ. |
| UI03 | P1 | Thông báo | Kết hợp DB01 thủ công | Chụp màn hình hai phản hồi rồi dùng liên kết quay lại. | Người thành công thấy biên nhận và mở được lịch. Người còn lại thấy Lớp đã đầy và chọn được lớp khác. |
| UI04 | P1 | Gián đoạn kết nối | Hồ sơ thử nghiệm, đã tải lịch | Dùng chế độ Offline của trình duyệt, mở danh sách lớp, bật Online và tải lại. | Khi ngoại tuyến không hiện xác nhận đăng ký mới. Khi có mạng tải lại được dữ liệu đúng. Ghi rõ lỗi do trình duyệt hay ứng dụng hiển thị. |
| UI05 | P2 | Thứ tự lịch | A có ít nhất hai lớp | Sau F03 chuyển sang lịch, so thứ và giờ với danh sách lớp. | Mỗi lớp hiện một lần, đúng thứ và khung giờ, IT101 đứng trước IT205. |

Ba chức năng *Hủy đăng ký*, *kiểm tra trùng lịch* và *đặt lại dữ liệu IT303* đã được triển khai và kiểm thử trong bộ tự động hóa mới (`test_roles.py`, `test_rules.py`); bảng 34 ca ở `Test-Run.csv` giữ phạm vi đối chiếu ban đầu trước khi mở rộng.

<a id="doi-chieu"></a>

## Lệnh đối chiếu

### Q1 · Lịch và biên nhận

```sh
dc exec -T -u postgres db psql -d campus -c "
SELECT student_code, course_code, receipt_id
FROM enrollment e JOIN student s ON s.id=e.student_id
JOIN section c ON c.id=e.section_id ORDER BY 1,2;"
```

### Q2 · Kết nối của hai Portal

```sh
dc exec -T -u postgres db psql -d campus -c "
SELECT DISTINCT usename, ssl, version, client_dn
FROM pg_stat_ssl JOIN pg_stat_activity USING(pid)
WHERE usename IN ('portal_a','portal_b') ORDER BY 1;"
```

### Q3 · Sĩ số

```sh
dc exec -T -u postgres db psql -d campus -c "
SELECT course_code, count(receipt_id) AS enrolled, capacity,
       capacity-count(receipt_id) AS available
FROM section c LEFT JOIN enrollment e ON c.id=e.section_id
GROUP BY c.id ORDER BY 1;"
```

### HTTP và HTTPS

```sh
curl -sS -D - -o /dev/null http://localhost/login
curl -sSI http://localhost/login
curl -sS -D - -o /dev/null --cacert secrets/web/cert.pem https://localhost/login
curl -sS -D - -o /dev/null --cacert secrets/web/cert.pem https://127.0.0.1/login
openssl x509 -in secrets/web/cert.pem -noout -fingerprint -sha256
```

Lệnh dùng địa chỉ IP dự kiến báo lỗi xác minh tên. Đối chiếu trang đăng nhập bằng trình duyệt cho TLS03.

Xem quy trình bảo trì và chế độ Demo ở mục 7–8 của [hướng dẫn thủ công](#thu-cong).

<a id="pytest"></a>

## Chạy tự động

Từ PowerShell tại thư mục gốc repo, sau khi [cài môi trường kiểm thử](README.md), chạy như sau.

```powershell
Set-Location implement/infra/tests
.\.venv\Scripts\python.exe -m pytest -v
```

Mở `report.html` trong thư mục vừa chạy. Pytest tự tạo lab riêng, không cần dừng campus hoặc thực hiện phần chuẩn bị thủ công. Các bài kết hợp dùng chung mã trong [danh mục 34 ca](#ca-goc). Ví dụ DB01, DB02 và DB04 cùng kiểm tra một lượt đăng ký đồng thời. Xem hướng dẫn để biết phần nào còn cần đánh giá bằng mắt.

<a id="mo-rong"></a>

## Phiếu 58 ca theo 11 nhóm

### 1. Kiến trúc triển khai (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| ARC-01 | Đối chiếu trạng thái dịch vụ với [Compose](../compose.yaml). | Có đủ lb, nginx, apache, portal_a, portal_b và db đang chạy. DB báo healthy. | Chưa chạy | — |
| ARC-02 | Đọc [portal.cfg](../portal.cfg) và đối chiếu chế độ đang dùng. | Listener 443 chạy TCP passthrough. TLS của trình duyệt kết thúc tại web server. | Chưa chạy | — |
| ARC-03 | Đối chiếu [Nginx](../../web/nginx.conf) với volume của portal_a. | Nginx nhận HTTPS và chuyển yêu cầu tới Portal A qua socket_a. | Chưa chạy | — |
| ARC-04 | Đối chiếu [Apache](../../web/apache.conf) với volume của portal_b. | Apache nhận HTTPS và chuyển yêu cầu tới Portal B qua socket_b. | Chưa chạy | — |
| ARC-05 | So đường dẫn socket ở web server và Gunicorn trên từng nhánh. | Cùng đường dẫn /socket/app.sock trong mỗi cặp, hai cặp dùng volume riêng. | Chưa chạy | — |
| ARC-06 | Đối chiếu thành viên hai mạng và cổng công bố. | lb, nginx, apache thuộc web. Hai portal và db thuộc data nội bộ. Chỉ lb công bố cổng 80 và 443 trên localhost ở cấu hình mặc định. | Chưa chạy | — |

### 2. Chứng chỉ X.509 và TLS (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| TLS-01 | Mở trình xem chứng chỉ HTTPS và đối chiếu bản công khai của lab. | Chứng chỉ tự ký khớp bản lab theo dấu vân tay SHA-256. | Chưa chạy | — |
| TLS-02 | Đọc Subject Alternative Name của chứng chỉ web. | Có DNS:localhost và không có IP SAN cho 127.0.0.1. | Chưa chạy | — |
| TLS-03 | Ghi thời điểm kiểm tra và hai mốc hiệu lực chứng chỉ. | Thời điểm kiểm tra nằm trong khoảng hiệu lực. | Chưa chạy | — |
| TLS-04 | Đọc chính sách TLS của cả hai máy chủ và ghi phiên bản của phiên trình duyệt. | Cả hai cấu hình cho phép TLS 1.2 và 1.3. Ghi riêng phiên bản thực tế của phiên đã quan sát. | Chưa chạy | — |
| TLS-05 | Đối chiếu dấu vân tay từ hai kết nối đã xác định nhánh qua nhật ký. | Hai nhánh trình cùng chứng chỉ web. Thiếu bằng chứng định danh một nhánh thì ghi Bị chặn. | Chưa chạy | — |
| TLS-06 | Ghi đủ ba tình huống trong bảng xác minh cuối phiếu. | Phân biệt lỗi tin cậy với lỗi tên máy chủ. Dấu vân tay không đổi. | Chưa chạy | — |

### 3. HTTP và HTTPS (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| WEB-01 | Ở chế độ Portal, mở http://localhost/login và xem phản hồi đầu tiên. | Máy chủ trả 308 tới https://localhost/login. Chuyển hướng nội bộ của trình duyệt chưa đủ chứng minh mã 308. | Chưa chạy | — |
| WEB-02 | Mở https://localhost/login với hồ sơ lab đã tin cậy chứng chỉ. | GET trả 200 và hiển thị biểu mẫu đăng nhập. | Chưa chạy | — |
| WEB-03 | Tải trang, xem các tài nguyên CSS, JavaScript và ảnh trong Network. | Tài nguyên cần thiết tải thành công qua HTTPS, giao diện hiển thị đầy đủ. | Chưa chạy | — |
| WEB-04 | Trong chế độ Demo riêng, đối chiếu biểu mẫu HTTP và HTTPS chỉ với SV-DEMO. Ghi nội dung hiển thị ở hai đầu và giải thích đường truyền. | Hai lượt dùng cùng dữ liệu mẫu. Nêu rõ HTTPS bảo vệ đoạn trình duyệt đến Nginx, hai đầu vẫn xử lý được nội dung. Trở về Portal sau ca. | Chưa chạy | — |

### 4. Phân phối kết nối (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| LB-01 | Đối chiếu listener TLS trong cấu hình HAProxy. | Dùng roundrobin cho hai đích nginx:443 và apache:443. | Chưa chạy | — |
| LB-02 | Ghi nhánh của các kết nối HTTPS độc lập bằng X-Branch hoặc nhật ký tương ứng. | Có phản hồi thành công từ cả portal_a và portal_b. F5 có thể dùng lại kết nối TCP. | Chưa chạy | — |
| LB-03 | So lịch cùng sinh viên trên hai nhánh khi dữ liệu không đổi. | Danh sách lớp, lịch và biên nhận khớp nhau. | Chưa chạy | — |
| LB-04 | Theo dõi cùng hồ sơ đã đăng nhập qua hai kết nối được xác nhận khác nhánh. | Phiên còn hạn mở được lịch trên cả hai nhánh mà không cần đăng nhập lại. | Chưa chạy | — |

### 5. Khả năng chuyển nhánh (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| HA-01 | Ghi trạng thái HAProxy trước đợt bảo trì lab. | Cả hai nhánh UP. Đã có phiên sinh viên còn hạn và ảnh lịch ban đầu. | Chưa chạy | — |
| HA-02 | Trong đợt bảo trì Nginx, ghi thời điểm bắt đầu và kết nối mới thành công đầu tiên qua Apache. | Apache phục vụ trong tối đa 10 giây. Ghi thời gian thực đo. | Chưa chạy | — |
| HA-03 | Sau khi cả hai nhánh UP, lặp lại với đợt bảo trì Apache. | Nginx phục vụ trong tối đa 10 giây. Ghi thời gian thực đo. | Chưa chạy | — |
| HA-04 | Sau mỗi đợt, đối chiếu trạng thái và yêu cầu mới tại nhánh vừa trở lại. | Nhánh trở lại UP và nhận kết nối mới thành công. | Chưa chạy | — |
| HA-05 | Dùng lại hồ sơ ban đầu để mở lịch sau mỗi lần chuyển nhánh. | Đúng sinh viên và dữ liệu, phiên còn hạn vẫn dùng được. Ghi riêng nếu kết nối cũ bị ngắt. | Chưa chạy | — |

### 6. Kết nối PostgreSQL (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| MTLS-01 | Đối chiếu chứng chỉ công khai của DB với CA nội bộ và tên dịch vụ. | Chứng chỉ do CA nội bộ cấp, SAN khớp db. | Chưa chạy | — |
| MTLS-02 | Đối chiếu danh tính chứng chỉ ứng dụng A với vai trò PostgreSQL. | Danh tính portal_a khớp vai trò kết nối của A. | Chưa chạy | — |
| MTLS-03 | Đối chiếu danh tính chứng chỉ ứng dụng B với vai trò PostgreSQL. | Danh tính portal_b khớp vai trò của B và khác chứng chỉ A. | Chưa chạy | — |
| MTLS-04 | Đối chiếu cấu hình client, chính sách xác thực DB và trạng thái hai kết nối ứng dụng. | Cả hai dùng verify-full, PostgreSQL yêu cầu chứng chỉ ứng dụng và ghi nhận TLS cho cả hai vai trò. | Chưa chạy | — |

### 7. Chức năng sinh viên (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| STU-01 | Đăng nhập SV001 bằng hồ sơ A trên bộ mẫu mới. | POST /login trả 303, /dashboard trả 200, hiển thị Nguyễn Minh Anh và IT101. | Chưa chạy | — |
| STU-02 | Đăng nhập SV002 bằng hồ sơ B. | Hiển thị Trần Hoàng Nam và IT205 trên bộ mẫu mới. | Chưa chạy | — |
| STU-03 | So thông tin /dashboard của A với lịch và đăng ký ban đầu. | Đúng học kỳ, sinh viên và tổng số học phần. | Chưa chạy | — |
| STU-04 | Mở /timetable ở chế độ tuần và danh sách. | Mỗi lớp xuất hiện một lần, đúng thứ và giờ. IT101 của A vào thứ 2, 07:30–09:30 trên bộ mẫu. | Chưa chạy | — |
| STU-05 | A chưa có IT205. Ghi số chỗ, đăng ký IT205 tại /sections và lưu mã biên nhận. | Chỗ trống giảm một, lịch và danh sách cùng hiển thị IT205 với một biên nhận. | Chưa chạy | — |
| STU-06 | Hủy IT205 vừa đăng ký khi lớp còn mở và xác nhận. | IT205 rời lịch của A, số chỗ trở lại như trước STU-05. | Chưa chạy | — |
| STU-07 | Mở /history sau hai thao tác trên. | Có cả sự kiện đăng ký và hủy đúng lớp, còn tra được biên nhận cũ. | Chưa chạy | — |
| STU-08 | Đăng xuất rồi mở lại /timetable từ thanh địa chỉ. | Trở về /login, không hiển thị lịch của phiên đã kết thúc. | Chưa chạy | — |

### 8. Chức năng quản trị (P1)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| ADM-01 | Đăng nhập ADMIN bằng hồ sơ C. | Mở được /admin với giao diện quản trị. | Chưa chạy | — |
| ADM-02 | Mở /admin/students, đối chiếu hai dòng sinh viên mẫu. | Mã và họ tên khớp hồ sơ A, B. | Chưa chạy | — |
| ADM-03 | Mở /admin/courses và xem chi tiết IT303. | Lớp mẫu có sức chứa một, danh sách sinh viên khớp sĩ số. | Chưa chạy | — |
| ADM-04 | Giữ /admin/registrations ở trang đầu, không lọc hoặc mở hộp thoại. Quan sát khi A thực hiện STU-05. | Giao dịch mới xuất hiện qua cơ chế tự cập nhật. Ghi độ trễ quan sát được. | Chưa chạy | — |
| ADM-05 | Lọc giao dịch theo sinh viên hoặc lớp đã có và xóa bộ lọc. | Các dòng khớp điều kiện, xóa lọc trả về danh sách ban đầu nếu dữ liệu không đổi. | Chưa chạy | — |
| ADM-06 | Xuất CSV cho trang đang xem và so số dòng cùng mã lớp. | Dữ liệu khớp trang và bộ lọc đang hiển thị. Không tính dòng tiêu đề. | Chưa chạy | — |

### 9. Tính toàn vẹn giao dịch (P0)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| DATA-01 | Khi IT303 trống và còn một chỗ, A và B cùng mở /sections rồi xác nhận gần đồng thời. So hai lịch với C. | Chỉ một đăng ký mới được xác nhận. Một người nhận biên nhận, người kia thấy lớp đầy. Sĩ số bằng một. | Chưa chạy | — |
| DATA-02 | Dùng kịch bản lab có bằng chứng giao dịch đã ghi nhưng phản hồi bị mất. Gửi lại cùng đăng ký và so biên nhận, số dòng, sĩ số. | Trả đúng biên nhận cũ, không tăng số dòng hoặc sĩ số. Nếu chỉ thử gửi lại thông thường, ghi Bị chặn cho phần mất phản hồi. | Chưa chạy | — |
| DATA-03 | A đã có IT101. Đối chiếu giờ IT306 và thử chọn lớp này trong giao diện. | Hai lớp cùng thứ 2, 07:30–09:30. Hệ thống ngăn đăng ký trùng, lịch A và sĩ số IT306 giữ nguyên. | Chưa chạy | — |
| DATA-04 | Dùng số liệu trước và sau STU-06 để so sĩ số, đăng ký còn hiệu lực và lịch sử. | Sĩ số giảm đúng một, đăng ký cũ không còn hiệu lực, lịch sử vẫn còn. | Chưa chạy | — |
| DATA-05 | So kết quả DATA-01 trên lịch A, B và trang quản trị của C. | Chỉ người nhận chỗ có IT303 trong lịch. Danh sách lớp và giao dịch khớp người đăng ký, sĩ số và biên nhận. | Chưa chạy | — |

### 10. Nhật ký (P1)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| LOG-01 | Đối chiếu một yêu cầu thành công của mỗi nhánh trong nhật ký web. | Có thời điểm UTC, mã yêu cầu, nhánh, TLS, bộ mã, trạng thái và độ trễ. | Chưa chạy | — |
| LOG-02 | Chọn một mã yêu cầu từ nhật ký web và đối chiếu với nhật ký ứng dụng. | Tìm được cùng mã ở đúng ứng dụng, thời gian và kết quả phù hợp. | Chưa chạy | — |
| LOG-03 | So giao dịch STU-05 với nhật ký nghiệp vụ đã che dữ liệu cá nhân. | Có kết quả và mã biên nhận tương ứng. Không có nội dung biểu mẫu, mật khẩu, cookie hoặc khóa riêng. | Chưa chạy | — |

### 11. Lưu trữ và phục hồi (P1)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| REC-01 | Trong lab có bản sao lưu, ghi tên volume và số liệu trước, sau khi tạo lại container DB với cùng volume. | Sĩ số, đăng ký và biên nhận giữ nguyên. Không xóa volume. | Chưa chạy | — |
| REC-02 | Tạm ngưng ghi, dùng quy trình phục hồi trong README với DB trống riêng. Đối chiếu báo cáo phục hồi và trạng thái phiên. | Số hàng và checksum dữ liệu nghiệp vụ khớp, biên nhận và sĩ số đúng, không phục hồi phiên cũ hoặc bộ đếm xác thực. | Chưa chạy | — |

### 12. Giao diện và tương thích (P1)

| Mã | Thao tác và điều kiện | Kết quả mong đợi | Trạng thái | Thực tế và bằng chứng |
|---|---|---|---|---|
| UI-01 | Trên Chrome, đăng nhập, mở lịch rồi xem danh sách lớp. | Trang tải đủ, điều hướng và hiển thị đúng dữ liệu. | Chưa chạy | — |
| UI-02 | Lặp lại trên Edge với cùng dữ liệu. | Kết quả nghiệp vụ khớp Chrome, không có lỗi hiển thị cản trở thao tác. | Chưa chạy | — |
| UI-03 | Xem trang đăng nhập, lịch và đăng ký ở chiều rộng 360 và 768 px. | Không tràn ngang toàn trang, nút bấm và biên nhận không chồng chữ. | Chưa chạy | — |
| UI-04 | Xem cùng các trang ở chiều rộng 1440 px. | Bảng thẳng hàng, tiêu đề dễ đọc, các nút thao tác hiển thị đầy đủ. | Chưa chạy | — |
| UI-05 | So tên sinh viên, tên môn và thông báo tiếng Việt ở giao diện và CSV. | Hiển thị đúng dấu, không có ký tự lỗi mã hóa. | Chưa chạy | — |

<a id="phieu-do"></a>

## Phiếu đo bổ sung

### TLS-06 — Xác minh chứng chỉ

Giữ nguyên chứng chỉ và dùng hồ sơ lab có trạng thái tin cậy tương ứng. Không bỏ qua cảnh báo để ghi Đạt.

| URL | Tin cậy | Mong đợi | Thực tế và SHA-256 |
|---|---|---|---|
| https://localhost/login | Chưa | Tên khớp, chứng chỉ chưa được tin cậy | Chưa đo |
| https://localhost/login | Có | Xác minh thành công | Chưa đo |
| https://127.0.0.1/login | Có | Không khớp địa chỉ vì thiếu IP SAN | Chưa đo |

### HA-02 và HA-03 — Thời gian chuyển nhánh

Dùng cùng một đồng hồ. Tính thời gian chuyển nhánh từ lúc bắt đầu bảo trì đến khi nhận phản hồi thành công đầu tiên qua kết nối mới ở nhánh còn lại. Ghi cả khoảng cách giữa các lần quan sát để biết độ chính xác của phép đo.

| Hướng chuyển | Bắt đầu | Thành công | Chênh lệch (giây) | Phiên và bằng chứng |
|---|---|---|---|---|
| Nginx → Apache | — | — | Chưa đo | — |
| Apache → Nginx | — | — | Chưa đo | — |

### DATA-01 và DATA-02 — Ghi nhận giao dịch

| Mốc | Kết quả A | Kết quả B | Sĩ số / sức chứa | Biên nhận và bằng chứng |
|---|---|---|---|---|
| Trước khi đăng ký IT303 | — | — | Chưa đo | — |
| Sau hai lượt xác nhận | — | — | Chưa đo | — |
| Giao dịch đã ghi, phản hồi bị mất trong ca riêng | — | — | Chưa đo | — |
| Sau khi gửi lại cùng giao dịch | — | — | Chưa đo | — |

<a id="tong-ket"></a>

## Tổng kết lượt chạy của phiếu 58 ca

| Tổng số ca | Đạt | Không đạt | Bị chặn | Chưa chạy |
|---:|---:|---:|---:|---:|
| 58 | 0 | 0 | 0 | 58 |

Cập nhật bốn cột trạng thái sao cho tổng bằng 58. Báo cáo riêng số tiêu chí thiết kế đạt trên 7. Với mỗi sai lệch, ghi mã ca, điều kiện tái hiện, kết quả thực tế, bằng chứng, ảnh hưởng và kết quả chạy lại. Nêu rõ giới hạn của phép đo chuyển nhánh trên cùng một máy chủ.

**Kết luận nghiệm thu** — Chưa đánh giá.
