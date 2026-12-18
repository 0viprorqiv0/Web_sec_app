# Web-Sec — Việc còn lại

Cập nhật ngày 16/12/2026. Các mục dưới đây được để dành cho lần làm tiếp.

## Trạng thái hiện tại

- Bản thử [localhost:3000](https://localhost:3000) chạy code mới và dùng database riêng. Bản chính [localhost](https://localhost) ở cổng 443 vẫn chạy code cũ.
- Lượt QA gần nhất đạt 45/45 test trong Docker Compose riêng. Black, kiểm tra cú pháp JavaScript và shell, Docker Compose và `pip check` đã đạt.
- Playwright đã kiểm tra giao diện qua kết nối HTTPS do Python xác minh bằng chứng chỉ lab. Kho chứng chỉ của Chrome chưa được kiểm tra trực tiếp.

## Trước khi cập nhật bản chính

- [ ] **Linter** — Chọn cấu hình lint cho Python, chạy trên code ứng dụng và test, xử lý hoặc ghi rõ các cảnh báo còn lại.
- [ ] **Type checker** — Kiểm tra kiểu dữ liệu ở các module Flask và lớp truy cập PostgreSQL. Ghi lại công cụ, phiên bản và kết quả.
- [ ] **Dependency audit** — Đánh giá các phiên bản dependency của portal và QA. Ghi riêng kết quả vì `pip check` chỉ kiểm tra tính tương thích của các gói.
- [ ] **Chrome TLS** — Chạy lại nhóm test trình duyệt với `QA_NATIVE_TLS=1` trên Chrome đã tin cậy chứng chỉ lab. Xem [hướng dẫn QA](infra/tests/README.md).
- [ ] **Git** — Rà soát các file đã sửa và chưa được Git theo dõi. Loại trừ secrets, bản sao lưu và cấu hình cá nhân trước khi commit.
- [ ] **Migration thử** — Lần kiểm tra trên bản sao dữ liệu hiện tại bị gián đoạn. Cần xác nhận khôi phục và chạy migration thành công, đối chiếu tài khoản, học phần, đăng ký, biên nhận và lịch sử.
- [ ] **Cập nhật cổng 443** — Chờ yêu cầu triển khai riêng. Sao lưu dữ liệu, xác nhận phương án khôi phục, làm theo [hướng dẫn nâng cấp](infra/README.md) và kiểm tra lại cả hai nhánh portal.

## Để sau

- [ ] **Grafana** — Chưa triển khai. Xác định nhu cầu theo dõi đăng ký và chỉ số cần hiển thị trước khi tích hợp.
- [x] **Pentest** — Đã cập nhật bộ tự động hóa `infra/pentest/run.py --strict` (57/57 unit tests — gồm 53 test trong `infra/pentest/tests` + 4 test trong `app/test_app.py` — đạt), thu thập bằng chứng live (`pentest/evidence/20261218T181145Z/` và `pentest-results/raw/`), và hoàn thiện số liệu thực tế trong `Docs/Pentest-Report.md` cùng mục 6.5 của `Pentest-Testssl.md`.
