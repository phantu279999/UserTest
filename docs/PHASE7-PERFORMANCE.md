# Step 7 — Kiểm thử hiệu năng API bằng Locust

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

Cài trong môi trường riêng để tránh xung đột dependency của runner functional:

```powershell
python -m venv .venv-perf
.\.venv-perf\Scripts\Activate.ps1
python -m pip install -r requirements-performance.txt
python -m src.core.performance --config examples/performance-api.json --validate-only
python -m src.core.performance --config examples/performance-api.json --output-dir log/performance
```

Lệnh thực hiện từ gốc dự án. Sửa host tới môi trường kiểm thử của bạn; ví dụ mặc định yêu cầu API GET /health trả JSON {"status":"ok"}. Không tự khởi động server hay tạo dữ liệu.

## Cấu hình

- users: số virtual user đồng thời tối đa, không phải RPS.
- spawn_rate: số user tăng mỗi giây; duration_seconds bao gồm giai đoạn tăng tải.
- think_time: khoảng chờ ngẫu nhiên giữa các scenario, đơn vị giây.
- scenarios: tên duy nhất, weight nguyên dương để chọn scenario theo tỷ trọng tương đối.
- requests: chuỗi request tuần tự trong scenario; lỗi kiểm tra dừng scenario hiện tại, virtual user tiếp tục chọn scenario ở vòng sau.
- request hỗ trợ method, path tương đối, name (gom nhóm thống kê), headers, json body, timeout, expected_status và expected_json. JSON dùng đường dẫn dấu chấm và index mảng, không phải JSONPath đầy đủ.
- thresholds: p95_ms (mặc định 1000ms), failure_rate (tỷ lệ 0–1, mặc định 0.01). Áp dụng cho số liệu tổng tất cả request, gồm ramp-up; không có ngưỡng riêng endpoint hay giai đoạn warm-up.

Locust client đo request trực tiếp; không lặp runner Selenium/API functional để giả lập tải. Không tự theo redirect, không retry giao dịch. TLS xác minh mặc định. Expected status cho phép kiểm tra response 4xx/5xx có chủ đích. HTTP lỗi/timeout và JSON sai được tính failure.

## Báo cáo và mã thoát

Mỗi lần chạy có thư mục UTC timestamp riêng chứa report.html của Locust, stats_stats.csv, các CSV thống kê khác, locust.log và summary.json. Mã 0 khi có request và cả hai ngưỡng đạt; mã 1 khi ngưỡng không đạt, không có request hoặc lỗi vận hành. Chưa tạo summary.json nếu Locust không khởi động được; đọc locust.log. CSV percentile là ước lượng theo bucket của Locust, không phải phân vị chính xác từ toàn bộ raw samples.

## Giới hạn

Đây là API load test với một mức users và tốc độ tăng tải; chưa có distributed workers, custom load shape, UI cấu hình performance hoặc tái sử dụng tự động case functional. Chưa có dataset tài khoản riêng theo user, extraction/token động, setup/teardown nghiệp vụ hay che secret toàn diện; chưa thích hợp cho luồng đăng nhập động cần các tính năng đó. Header/JSON hiện là dữ liệu tĩnh. Mỗi HttpUser có HTTP session riêng theo cơ chế Locust.

Parent có giới hạn thời gian chạy duration+60 giây; request có timeout riêng. Chưa bảo đảm cleanup toàn bộ process tree khi bị kill từ ngoài. Chỉ chạy tải trên môi trường được phép và chuẩn bị dữ liệu phù hợp. Chưa kiểm chứng trên Windows/Python 3.14.

## Xác minh

Có kiểm thử ngưỡng thất bại, trường hợp không có request và cấu hình không hợp lệ. Kiểm thử tích hợp chạy Locust subprocess thật với hai virtual user gửi tải đến HTTP server localhost và kiểm tra HTML/summary. Không coi bài chạy ngắn này là benchmark hiệu năng hệ thống thật.

Trong môi trường container không đọc được thông tin process bằng psutil, có thể đặt `monitor_resources: false` để tắt riêng theo dõi CPU/RAM của Locust. Thống kê request và threshold vẫn giữ nguyên; không có cảnh báo bão hòa CPU máy tạo tải. Test tích hợp tại môi trường thực hiện dùng chế độ này do psutil không đọc được PID. Mặc định vẫn bật theo dõi tài nguyên.

Bản bàn giao dùng Locust 2.47.0, đã xác minh 70 kiểm thử toàn dự án đạt, gồm 6 kiểm thử performance. CI có job performance-integration riêng với dependency performance để tránh trộn các dependency pin cũ của functional runner.
