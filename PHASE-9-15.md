# Hướng dẫn nâng cao cho UserTest Studio

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

Ảnh lỗi và video từng tab có công tắc riêng ở **Cấu hình chạy**. Debug và trace nằm trong **Nâng cao**. Nhấn **Lưu cấu hình chạy** trước khi bắt đầu debug. Xem [Cấu hình chạy trình duyệt](CAU-HINH-CHAY.md).

## Bắt đầu nhanh

Giải nén vào thư mục có quyền ghi. Windows mở run.bat. Linux/macOS chạy sh run.sh. Dùng Python 3.12 và mạng để cài phụ thuộc lần đầu. Khi nâng cấp từ bản cũ, sao lưu thư mục runs trước khi chuyển sang bản mới. Cài đặt mới không tự tìm dữ liệu ở thư mục khác. Đường dẫn mặc định là http://127.0.0.1:8765. Các bước nâng cao dùng Playwright hoặc Patchright. Giao diện cũ và Selenium vẫn dành cho các cấu hình trước đây.

Thử ngay trên demo lưu nháp. Chọn bước Nhập nội dung → Nâng cao → chọn đến bước cuối → for_each → Tạo khối. Chạy test. Mỗi dòng dữ liệu mở trang một lần và thực hiện ba bước hai lần, tổng cộng 14 bước cho hai dòng. Để dùng giá trị lặp, vào Chỉnh JSON bước của khối và thay cả giá trị nhập và kỳ vọng bằng ${vars.item}. Nhấn Lưu phiên bản khi hoàn tất.

Muốn xem ví dụ dùng nhiều tệp, mở terminal ở thư mục UserTest, kích hoạt môi trường Python rồi chạy lệnh dưới. Demo chạy trên HTML cục bộ, không cần API key.

```sh
python main.py --engine playwright --config examples/advanced/flow.json --suite Smoke --output-dir out --evidence
```

Mở out/report.html. Hai dòng CSV được mở rộng thành hai case và 20 bước lá. Kết quả lệnh CLI có mã 0 khi thành công.

## Luồng nghiệp vụ

Nâng cao cho phép gói một dãy bước liên tiếp thành if, while, for_each, retry, setup, teardown, try_catch hoặc call_flow. Có thể kéo thả cả khối và sửa phần bên trong qua Chỉnh JSON bước. Flow dùng chung có thể nhận tham số qua args và ${args.name}. Chọn đúng phần tử trước khi tạo điều kiện. Nhánh else mặc định trống. Khi tạo try_catch bằng giao diện, nhánh catch mặc định lưu lỗi vào biến caught. Hãy sửa catch thành kiểm tra nghiệp vụ để tránh che lỗi không mong muốn.

| Cú pháp | Ý nghĩa |
|---|---|
| if + condition + then + else | Đánh giá điều kiện khi chạy |
| for_each + items + var + steps | Duyệt mảng và đọc biến bằng ${vars.item} |
| while + condition + limit + steps | Dừng khi điều kiện sai, báo lỗi nếu vượt giới hạn |
| break, continue | Thoát hoặc bỏ qua lượt lặp |
| setup, teardown | Khai báo ở cấp cao nhất của steps. Chạy chuẩn bị trước và dọn sau cả khi lỗi |
| set_variable + var + value | Lưu giá trị trong phạm vi một case |
| extract_text, extract_attribute | Cần target, var và thêm attribute nếu lấy thuộc tính |
| wait_until, assert_value | Chờ hoặc kiểm tra condition ngay |
| retry | Thử lại bước chỉ đọc. Dùng limit cho số lần thử |
| try_catch | Dùng steps, catch và finally. Lỗi được xử lý mang trạng thái RECOVERED |
| call_flow hoặc call | Dùng flow và args. Định nghĩa trong flows của bộ kịch bản |

Điều kiện UI dùng type là visible, hidden hoặc enabled và target. Điều kiện dữ liệu dùng equals, not_equals, contains hoặc truthy với left và right. Không chạy mã Python nhập từ JSON. Giới hạn lặp mặc định 100, tối đa 1000. Ngân sách 10.000 bước mỗi case, kể cả khối điều khiển. Biến runtime dùng ${vars.x}, còn ${data.x} và ${env.x} được giải quyết khi biên dịch.

## Kho phần tử và Inspector

Trong cửa sổ ghi, giữ Shift khi rê chuột để tô sáng và nhấn vào phần tử để lấy selector. Dừng ghi, dùng Chỉ nhập phần tử để giữ case hiện tại. Xem tab Phần tử, chọn Đặc điểm và iframe để sửa thông tin. Có thể thêm role, tên truy cập, scope và CSS/XPath. Inspector tạo CSS duy nhất và các lựa chọn phụ nếu thuộc tính phù hợp. XPath tự sinh cho ID đơn giản. Cần xem lại các selector dùng vị trí. 

Nâng cao → Kho theo trang cho phép nhập/xuất JSON từng trang. Khi nhập editor.json với tên editor, khóa save thành editor.save. Studio giữ bản tổng hợp trong elements.json để lưu phiên bản. CLI/SDK hỗ trợ khai báo riêng từng file bằng element_pages như trong examples/advanced. Phải dùng CLI cho file có tham chiếu tới tài nguyên ngoài. Với --update-elements, CLI lưu bản cũ trước khi thay từng tệp có đề xuất mới. Không chạy song song các tiến trình ghi cùng catalog.

## Tìm lại phần tử và AI

DOM fingerprint lưu tag, role, type, nhãn và thẻ cha. Khi không tìm thấy, thuật toán cục bộ so sánh tối đa 120 ứng viên. Cần cùng tag, role và type, từ 70 điểm, cách ứng viên thứ hai ít nhất 12 điểm và có thuộc tính ổn định duy nhất. Điểm là quy tắc xếp hạng nội bộ. Mặc định chỉ đề xuất CSS. Chỉ bật trust_fingerprint bằng true cho phần tử QA có thể tự thao tác. Điều kiện tự dùng gồm 100 điểm, nhãn chính xác và không có ràng buộc role riêng.

AI mặc định tắt. Dùng allow_ai và prompt trên từng nút, chọn chế độ trong Studio hoặc --gemini-suggest hay --gemini-auto trên CLI. Đổi provider bằng biến USERTEST_AI_PROVIDER trước khi mở ứng dụng. Tên cờ CLI giữ tương thích. Tạo case tiếng Việt tự do vẫn dùng Gemini.

| Provider | Biến cần đặt |
|---|---|
| gemini | GEMINI_API_KEY, GEMINI_MODEL |
| openai | OPENAI_API_KEY, OPENAI_MODEL |
| anthropic | ANTHROPIC_API_KEY, ANTHROPIC_MODEL |
| ollama | OLLAMA_MODEL, dịch vụ tại 127.0.0.1 cổng 11434 |

Dùng python -m pip install ".[ai]" để cài thêm các SDK tùy chọn. USERTEST_AI_LIMIT mặc định 10 lượt gọi cho mỗi tiến trình đối với tìm nút và chẩn đoán. Cache trong bộ nhớ. ai-usage.json ghi lượt gọi và cache hit, không phải hóa đơn theo token. Sinh case không dùng giới hạn này.

Bật USERTEST_VISION=1 cùng vision bằng true trên nút và chọn Gemini để gửi ảnh đã che input, textarea, contenteditable và data-private khi có nhãn nút. Vision chỉ đề xuất chỉ số nút để duyệt. Không tự click theo tọa độ từ AI. Một số nội dung khác trên ảnh vẫn có thể riêng tư. Khi bật USERTEST_AI_DIAGNOSIS=1 cùng evidence, ứng dụng gửi loại lỗi, tên bước và tên ngoại lệ cho provider để nhận gợi ý. Các cờ này độc lập. Chỉ bật trên dữ liệu được phép chia sẻ.

## Debug và báo cáo

Nâng cao → Debug từng bước rồi Chạy test. Tab Kết quả cho phép bước tiếp, tiếp tục, tạm dừng và dừng. Đặt điểm dừng ở bảng sửa bước. Debug từ bước đang chọn sẽ chạy setup và phần còn lại của case trên phiên trình duyệt mới, không tự khôi phục các biến của bước bị bỏ qua. Khi dừng tại bước có locator, có thể thử CSS khác cho phiên chạy. Với bước đọc bị lỗi, có thể sửa và thử lại. Lưu thay đổi lâu dài ở Phần tử. Sau 10 phút không có lệnh, phiên dừng. Chỉ dùng một worker. Debug qua Studio điều khiển CLI bằng các tệp debug.json và control.json.

Bật **Nâng cao → Lưu trace và sự kiện** để có trace.zip, events.json, cây DOM rút gọn và gợi ý chẩn đoán khi lỗi. Bật **Chụp ảnh khi bước bị lỗi** và **Ghi video từng tab** riêng trong Cấu hình chạy. Video WebM hoàn tất sau khi đóng cửa sổ kiểm thử. Mở trace bằng python -m playwright show-trace out/trace.zip. Riêng CLI dùng --evidence mà không có --browser-settings, nếu có FFmpeg hỗ trợ libx264 và CDP thì replay.mp4 ghép các khung hình thay đổi của tab đầu ở 5 fps. Tốc độ phát có thể khác thời gian thật. events.json chỉ lưu loại log console, mã HTTP, loại tài nguyên và phương thức. Trace gốc, ảnh, video và debug có thể chứa thông tin nhạy cảm. Không đưa vào kho mã hay chia sẻ công khai. Dùng tài khoản và dữ liệu QA.

## Dữ liệu

Nâng cao → Nhập dữ liệu → CSV UTF-8, JSON mảng object hoặc XLSX với dòng đầu là tên cột. Có thể sinh tên, thành phố, safe_email, word, random_int, uuid4, date, company, bothify bằng Faker. Xem trước bốn dòng rồi gắn vào case. Tệp giao diện giới hạn 700 KB và tổng yêu cầu lưu/chạy tối đa 1 MiB. CLI/SDK đọc tới 10.000 dòng. Đường dẫn tệp tính từ flow.json.

Ví dụ dưới là các mục để lựa chọn trong data_sources của CLI. Chỉ giữ những nguồn bạn thực sự dùng vì chúng được đọc cả khi validate.

```json
{
  "data_sources": {
    "products": {"file":"products.xlsx","sheet":"QA"},
    "orders": {"sqlite":"qa.db","table":"orders"},
    "remote": {"database_env":"QA_DB_URL","table":"products"},
    "api": {"api":"https://example.test/products","path":"items"},
    "people": {"faker":{"name":"name","city":"city"},"count":5,"seed":42}
  }
}
```

Cài python -m pip install ".[db]" khi dùng MySQL hoặc PostgreSQL. Biến QA_DB_URL chứa URL SQLAlchemy dùng mysql+pymysql hoặc postgresql+psycopg. Dùng kết nối chỉ đọc do nhóm QA cấp. Không lưu chuỗi kết nối trong flow. Đầu nối hiện đọc bảng và GET JSON, không cung cấp trình thực thi SQL tự do.

## Ghi nâng cao

Shift + nhấn lấy phần tử, Alt + nhấn ghi kiểm tra hiển thị, Ctrl + nhấn thêm hover. Trang mẫu tại /practice.html. Có hỗ trợ iframe cùng nguồn, Shadow DOM mở, chuyển tab theo thứ tự, select, nhập ngày HTML, contenteditable, một số phím tắt, drag/drop HTML5, click canvas theo vị trí, liên kết download, upload một tệp và hộp thoại JS. Khi ghi, hộp thoại JS tự được dismiss. Trình xem trước có thể gợi ý kiểm tra tiêu đề và báo thao tác lặp để bạn nhóm thành flow. Chưa tự nhận dạng đầy đủ mọi bảng động, date picker, rich text tùy biến hay thao tác kéo dựa trên tọa độ. Cần chỉnh bước thủ công nếu ứng dụng dùng widget riêng. Không ghi iframe khác nguồn hoặc shadow root đóng.

Bộ ghi chỉ lưu tên tệp upload. Khi chạy trong Studio, chọn Nâng cao → Tệp upload thử nghiệm và chọn đúng tệp cục bộ, tối đa 600 KB. Tệp được sao chép vào thư mục lần chạy. Bỏ chọn sau khi thử. Với CLI, đặt tệp trong fixtures cạnh flow.json. Tệp tải về nằm trong downloads của lần chạy. Ghi thao tác gây tác động thật lên trang. Chỉ dùng môi trường QA.

## SDK và plugin

Cài từ mã nguồn với python -m pip install . hoặc cài file wheel có sẵn. Sau đó python -m playwright install chromium. Lệnh usertest dùng cùng tham số như python main.py. Wheel dành cho SDK và runner. Studio cần bản ZIP đầy đủ. Chưa phát hành PyPI.

```python
from usertest import TestRunner, UserTest, keyword

@keyword("total")
def total(price, quantity):
    return price * quantity

runner = TestRunner("examples/advanced", environment="default", output="out")
assert runner.run_suite("Smoke") == 0

with UserTest("examples/draft") as test:
    import json
    from pathlib import Path
    config = json.loads(Path("examples/draft/flow.json").read_text(encoding="utf-8"))
    test.open(config["environments"]["default"]["url"])
    test.fill("body", "QA")
    test.click("save")
    test.expect("result").to_have_text("QA")
```

Khi đã đăng ký trong cùng tiến trình Python, dùng bước {"id":"calc","type":"keyword","keyword":"total","args":{"price":4,"quantity":2},"var":"amount"}. Chỉ nạp plugin Python đáng tin cậy. Registry không tự truyền sang Studio hay worker con. Không nhập đường dẫn mã tùy ý từ JSON.

## Kiểm thử

Cài pytest cùng requirements-all.txt và requirements-smart.txt. Đặt USERTEST_CHROMIUM trỏ đến Chromium đã cài và chạy python -m pytest -q tests. Nếu thiếu biến đường dẫn thì các bài mở trình duyệt sẽ bỏ qua. Các kiểm thử dịch vụ AI dùng giả lập. Để tạo lại ZIP chạy python scripts/package_studio.py. Để build wheel chạy python -m pip install build rồi python -m build --wheel.
