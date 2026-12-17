# Giai đoạn 1 — Kết quả test đáng tin cậy

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

## Phạm vi

Củng cố runner Selenium và khả năng chạy bằng dòng lệnh/CI. Giữ cách đọc `config_actions.json` hiện tại. Đây chưa phải kiến trúc adapter đa engine; Playwright, API, Mobile và Locust được triển khai ở các giai đoạn sau.

## Cài đặt và chạy

Python 3.10 trở lên. Thực hiện tại thư mục gốc dự án sau khi giải nén.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python main.py --validate-only
python -m pytest -q
python main.py --driver chrome --config examples/smoke.json
```

Ví dụ `examples/smoke.json` dùng trang HTML trong data URL, không gửi request đến website bên ngoài. Cần cài Chrome để chạy thực tế. Selenium có thể cần tải driver ở lần khởi động trình duyệt đầu tiên; máy không có mạng cần chuẩn bị driver tương thích trước.

Chạy Grid:

```bash
python main.py --driver chrome_grid --config config_actions.json --timeout 10 --output-dir log
```

`--driver grid` vẫn được chấp nhận để tương thích Jenkinsfile. Mã thoát `0` khi tất cả bước đạt; `1` khi cấu hình lỗi, thao tác/kiểm tra lỗi hoặc đóng trình duyệt lỗi. Argparse trả `2` cho đối số dòng lệnh không hợp lệ.

Frontend:

```bash
cd frontend/fe-auto
npm ci
npm run build
npm run dev
```

Frontend vẫn là trình soạn JSON, chưa có backend để nhấn Run trực tiếp. Xuất cấu hình rồi chạy bằng CLI. Giao diện hỗ trợ một assertion trên mỗi bước; danh sách nhiều assertion được hỗ trợ qua JSON/CLI.

## Thay đổi hành vi

- Lỗi thao tác hoặc giá trị trả về `False` khiến bước thất bại; không bị thay bằng kết quả kiểm tra Passed.
- Lỗi được ghi theo từng bước. Mặc định bỏ qua các bước tiếp theo của cùng case; case tiếp theo vẫn được chạy.
- Có thể đặt `continue_on_failure: true` ở cấp case để tiếp tục các bước độc lập. Cần tự bảo đảm các bước đó không phụ thuộc bước lỗi.
- `switch_to_next_tab` chuyển sang handle kế tiếp theo thứ tự Selenium trả về. Không có tab kế tiếp thì báo lỗi, không tự quay vòng.
- Tìm đối tượng, click, input và assertion dùng explicit wait. Không tự chuyển click lỗi thành JavaScript click. Không tự retry toàn bộ giao dịch.
- `sleep` và `time_sleep_action` vẫn được đọc để tương thích. Đơn vị là giây; không tự thêm delay mới. Giá trị mặc định khi không khai báo là 0.
- Locator chấp nhận cả `css selector`/`css_selector`, `link text`/`link_text`, `tag name`/`tag_name`, `class name`/`class_name`, `partial link text`/`partial_link_text`.
- Kiểm tra alert chỉ đọc trạng thái. Muốn đóng alert, thêm action `accept_alert` hoặc `dismiss_alert` riêng.
- Action `verify` cho phép kiểm tra mà không phải click một đối tượng.
- Assertion `status` trên browser bị từ chối trước khi chạy. Request HEAD riêng không chứng minh status của navigation. API adapter hoặc cơ chế bắt response được bổ sung ở giai đoạn sau.
- Không tải ChromeDriver khi import module. Khởi tạo cấu hình sai bị chặn trước khi tạo browser qua CLI.
- Jenkins nhận đúng mã lỗi test. Chuyển requirements sang UTF-8 để đọc/cài đặt nhất quán.
- Sửa lỗi build TypeScript có sẵn: enum không tương thích `erasableSyntaxOnly` và các biến import/setter không được dùng.

## Báo cáo

Trong `--output-dir`:

- `test_case.log`: case, bước và trạng thái.
- `result_case_test.csv`: bốn cột như cũ, trạng thái `PASSED`, `FAILED`, `SKIPPED`; dùng CSV writer để bảo toàn dấu phẩy và xuống dòng.
- `results.json`: trạng thái boolean, trạng thái chi tiết, thời gian từng bước, expected/actual cho assertion.

Mỗi lần chạy ghi đè CSV/JSON tại cùng thư mục. Muốn giữ lịch sử, truyền thư mục đầu ra riêng cho mỗi lần chạy. Chưa có cơ chế che secret tổng quát: không đặt mật khẩu/token vào expected của assertion hoặc thông báo lỗi tùy chỉnh.

## Giới hạn và chuyển tiếp

- Các case vẫn dùng chung session browser theo hành vi của runner cũ. Mỗi case cần tự chuẩn bị trạng thái; chưa bảo đảm chạy song song hay cách ly dữ liệu/session.
- Chưa có chụp ảnh, video, báo cáo HTML, object repository hoặc environment profiles.
- Kiểm tra không có assertion được ghi `Action completed (no assertion)`; chỉ xác nhận thao tác hoàn thành, chưa chứng minh mục tiêu nghiệp vụ đúng.
- Kiểm thử hồi quy dùng driver giả lập để xác nhận lỗi runner và lifecycle. Không thay thế kiểm thử end-to-end trên browser thật.

## Bước tiếp theo

Chuẩn hóa schema case có ID, metadata nghiệp vụ, tags, dataset và environment profile; tách functional runner khỏi Selenium adapter. Cần trình chuyển đổi JSON cũ và đối chiếu kết quả trước khi đổi định dạng mặc định.

## Xác minh bản bàn giao

- `python -m pytest -q`: 36 passed.
- `python main.py --validate-only`: đạt với cấu hình gốc và `examples/smoke.json`.
- `python -m compileall -q main.py src tests`: đạt.
- `npm run build`: TypeScript và Vite build thành công.
- Môi trường thực hiện không có Chrome; chưa chạy end-to-end trên browser thật.
