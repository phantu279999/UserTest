# Phase 4 — Playwright và API → Web

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

Cài engine tùy chọn:

```bash
python -m pip install -r requirements-playwright.txt
python -m playwright install chromium
python main.py --engine playwright --config examples/smoke.json
```

Trên CLI, Playwright mặc định chạy Chromium ẩn. Dùng --browser-settings examples/browser-visible.json để hiển thị cửa sổ. Studio có tùy chọn Chromium, Firefox và WebKit. `--driver` chỉ áp dụng cho Selenium. `--engine selenium` là mặc định; cấu hình Web thuần cũ vẫn dùng runner cũ.

Một case có thể chứa api_request rồi đến input/click/verify. Dùng extract trong bước API và `${vars.name}` trong bước Web; biến được tách theo case. Browser được tạo khi gặp bước Web đầu tiên, API thuần không mở browser. API và browser không tự chia sẻ cookie/token; phải thiết kế các bước xác thực phù hợp. Session browser vẫn dùng chung giữa case như runner hiện tại.

Playwright hỗ trợ mở trang/tab mới, click, input (nối thêm), clear_and_input (thay nội dung), input_enter, enter, clear, hover và verify. Kiểm tra title/url/existence/display/text được hỗ trợ. Bản hiện tại có frames cho element và các bước tab, drag, dialog. Xem [hướng dẫn nâng cao](../PHASE-9-15.md). Không tự chuyển qua Selenium khi không hỗ trợ.

Ví dụ lấy tên từ API:

```json
{"run":["mixed"],"mixed":{"action":[
 {"type":"api_request","url":"http://localhost:8000/user","assertions":[{"type":"status","value":200}],"extract":{"username":"name"}},
 {"type":"get_domain","value":"http://localhost:8000/login"},
 {"type":"input","locator_type":"id","locator":"username","value":"${vars.username}"}
]}}
```

Chạy với `--engine playwright` hoặc Selenium mặc định. Report HTML/JSON/CSV thống nhất. Frontend chưa soạn API; mixed case viết qua JSON. Chưa chứng nhận tương thích toàn bộ dependencies trên Python 3.14. Các giới hạn API (cookie, redirect, socket timeout, secret) vẫn giữ như PHASE4-API.md.

## Xác minh bản bàn giao

56 kiểm thử hồi quy đạt, gồm transport HTTP tại localhost, truyền biến API → Web với web adapter giả lập, kiểm tra capability và lifecycle adapter Playwright. CLI validate-only với ví dụ smoke đạt. Việc tải Chromium tại môi trường thực hiện thất bại do gói tải không hợp lệ; chưa có xác minh browser end-to-end. Frontend không thay đổi ở bản này.
