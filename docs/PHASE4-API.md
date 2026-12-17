# Phase 4 — API adapter (bản đầu)

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

API runner dùng thư viện chuẩn Python, không mở browser. Vẫn cần cài dependency của dự án vì validator/report dùng chung với phần Web. JSON cũ và v2 đều nhận action `api_request`; dùng riêng một lần chạy chỉ gồm API. Web + API trong cùng run bị từ chối rõ ràng, chưa có chia sẻ context giữa hai engine.

Ví dụ:

```json
{
  "run": ["api"],
  "api": {"action": [
    {"type":"api_request", "method":"GET", "url":"http://localhost:8000/users/1",
     "assertions":[{"type":"status","value":200},{"type":"json","path":"id","value":1}],
     "extract":{"user_id":"id"}},
    {"type":"api_request", "url":"http://localhost:8000/users/${vars.user_id}",
     "assertions":[{"type":"status","value":200}]}
  ]}
}
```

Chạy `python main.py --config api.json --output-dir log/api`.

Trường hỗ trợ: method, url, headers, json (request body), assertions, extract. Assertion status và json dùng so sánh bằng. Path JSON dùng dấu chấm, hỗ trợ index mảng, ví dụ `items.0.id`. Không phải JSONPath đầy đủ; key chứa dấu chấm chưa hỗ trợ. Biến vars tách biệt theo case/dòng dataset. Chỉ extract khi assertions đạt. Mỗi request bắt buộc có ít nhất một assertion.

HTTP 4xx/5xx là response có thể kiểm tra, không tự coi là lỗi transport. Không tự theo redirect và không retry request. Timeout dùng `--timeout`; đây là timeout socket, không phải deadline tổng của request. TLS dùng xác minh mặc định. Không có cookie session tự động, upload multipart, streaming hay giới hạn kích thước body. Chưa tự che secret: không dùng dữ liệu nhạy cảm trong expected/actual và URL được ghi vào thông báo lỗi.

Kết quả JSON chứa expected/actual; báo cáo HTML/CSV dùng chung với Web. Giao diện chưa soạn API; cấu hình API được viết bằng JSON. Playwright adapter và luồng Web/API tích hợp chưa được triển khai trong bản này.

Kiểm thử có HTTP server thật tại localhost để xác nhận status 404, JSON assertion, truyền biến qua request tiếp theo và đường chạy CLI không tạo browser. Không dùng API bên ngoài.
