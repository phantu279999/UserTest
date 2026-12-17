# Viết test case bằng JSON và chạy từ dòng lệnh

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

Trong Studio, nhấn **Cấu hình chạy** để chọn trình duyệt và bật hoặc tắt Headless. CLI chạy ẩn mặc định với Playwright và Patchright. Thêm `--browser-settings examples/browser-visible.json` để chạy có cửa sổ trên desktop. Xem [Cấu hình chạy trình duyệt](CAU-HINH-CHAY.md).

## Chạy bản mẫu

Mở terminal ở thư mục có main.py. Dùng môi trường Python riêng (đã thử với Python 3.12). Demo dùng trang HTML nhúng trong URL, không đăng Facebook và không cần API key.

```sh
python -m pip install -r requirements-playwright.txt
python -m playwright install chromium
python main.py --engine playwright --config examples/draft/flow.json --validate-only
python main.py --engine playwright --config examples/draft/flow.json --history
```

Mở report.html trong thư mục được in ra. Xem trước tại examples/draft/sample-report/report.html. Hai dòng dữ liệu chạy thành hai case, mỗi case có 4 bước. Nút Xóa đang mang ID cũ của nút lưu. Báo cáo phải hiện save: role tại bước 3 và result: selector 2 tại bước 4.

Để dùng Patchright, cài thêm các gói tùy chọn rồi đổi engine.

```sh
python -m pip install -r requirements-smart.txt
python -m patchright install chromium
python main.py --engine patchright --config examples/draft/flow.json --history
```

Có thể đặt biến USERTEST_CHROMIUM đến file thực thi Chromium có sẵn. Có thể chỉnh hai file trong Studio, xem STUDIO.md. Selenium tiếp tục dùng cấu hình cũ.

## Viết và quản lý case

Nếu dùng CSS hoặc XPath, bạn có thể bỏ cả `role` và `name`. Khi đã điền một trường, cần điền cả hai. [Xem ví dụ sửa lỗi trong Studio](STUDIO.md).

1. Sao chép examples/draft sang thư mục module mới. Đổi environments.default.url thành URL môi trường test. elements_file tính từ thư mục chứa flow.json.
2. Trong flow.json, thêm case có id riêng và đưa id vào run. Mỗi step có id duy nhất, name dễ đọc, type và target nếu cần. Dùng datasets cho các biến thể dữ liệu, dùng flows và type call cho nhóm bước dùng chung (xem docs/PHASE3-FLOWS.md). Thêm verify để kiểm tra kết quả nghiệp vụ sau thao tác.
3. Trong elements.json, dùng tên ổn định như editor.save. Nhiều file flow có thể tham chiếu cùng một file element. Nếu cần thêm ngôn ngữ, dùng catalog tương ứng với ngôn ngữ đang test.
4. Xuất checklist cho tester. File đích phải chưa tồn tại. CSV chứa dữ liệu đã thay biến nên chỉ dùng dữ liệu kiểm thử có thể chia sẻ. Điền cột Thực tế và Pass/Fail. CSV không được nhập ngược vào runner.

```sh
python -m src.core.checklist examples/draft/flow.json manual.csv
```

Ví dụ bước nghiệp vụ và định nghĩa tương ứng trong elements.

```json
{"id":"save","name":"Lưu bản nháp","type":"click","target":"editor.save"}
```

```json
{"elements":{"editor.save":{"scope":"[role=dialog]","role":"button","name":"Lưu nháp","selectors":["[data-testid=save]","xpath=.//button[@id='save']"]}}}
```

## Quy tắc tìm và cập nhật

- scope tùy chọn phải hiển thị và duy nhất. Dùng XPath tương đối trong scope. Runner thử từng selector theo thứ tự. Nếu có role và name, cả hai phải khớp chính xác với vai trò và tên truy cập của phần tử. Nếu các selector đều trượt, runner tìm theo role và name trong cùng phạm vi. Có thể bắt đầu với selectors rỗng khi đã biết role và name.
- Nhiều kết quả ở một ứng viên sẽ làm bước thất bại ngay. Selector sai cú pháp cũng gây lỗi. Không click lại khi thao tác bị lỗi. Nếu chỉ dùng CSS/XPath, một selector cũ trỏ nhầm đúng một nút vẫn có thể gây click sai. Với thao tác quan trọng hãy thêm scope, role, name và xác minh kết quả trên môi trường test.
- Một worker và toàn bộ bước thành công thì suggestions.json ghi selector mới cho target đã gặp có role và name. Ưu tiên data-testid, data-test rồi id duy nhất trên trang. Bỏ qua các đề xuất mâu thuẫn giữa các lần gặp. Xem diff vì ID sinh động có thể thay đổi. Chỉ thu thập trên đường chạy đã thực thi.
- Để lưu tự động, chạy lệnh dưới trên bản đang quản lý bằng Git. Selector mới được chèn đầu danh sách, giữ các selector cũ. Không chạy nhiều tiến trình cùng sửa một catalog. Chạy lại sau khi cập nhật và kiểm tra báo cáo.

```sh
python main.py --engine playwright --config examples/draft/flow.json --history --update-elements
```

## Gemini tùy chọn

Xem [chế độ đề xuất, tự chọn và dữ liệu gửi đi](STUDIO.md).

## Dùng từ Python trong thư mục dự án

```python
from main import main
assert main(["--engine", "playwright", "--config", "examples/draft/flow.json", "--history"]) == 0
```

Có thể dùng src.core.catalog.load_suite và src.core.schema.compile_config để lấy kế hoạch đã mở rộng. Đây là mã nguồn dùng trong repo, chưa đóng gói lên PyPI.

## Chuyển mẫu Facebook

examples/facebook/elements.json chứa nguyên 52 định nghĩa. flows.source.json giữ 7 flow, privacy_labels, ai_healing và version từ bản gốc. Đây là dữ liệu đối chiếu, chưa phải suite chạy được. personal_profile_option thiếu selector. Các trường namespace và state chưa điều khiển runner. Không tự thực thi biểu thức when hoặc prompt cũ.

Khi chuyển từng flow, ánh xạ goto sang get_domain, click sang click với cùng target, fill_input sang clear_and_input nếu là input thông thường. Viết adapter và test riêng cho ensure_identity, set_privacy, lexical_paste, upload_files, advance_until và xử lý popup. Xác minh trạng thái cuối trước khi cho phép cập nhật selector. Dùng demo lưu nháp để thử trước khi tích hợp môi trường thật.

## Kiểm thử mã nguồn

Cài pytest, requirements-all.txt và requirements-smart.txt trong môi trường phát triển. Đặt USERTEST_CHROMIUM để chạy cả hai bài tích hợp với Chromium cục bộ, rồi chạy python -m pytest -q tests.
