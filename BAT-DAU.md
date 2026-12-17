# Ghi thao tác, viết bước bằng tiếng Việt và chạy theo nhóm

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

Dự án có tùy chọn trình duyệt riêng. Nhấn **Cấu hình chạy → Xem chậm · 500 ms → Lưu cấu hình chạy** để quan sát test. Tùy chọn này áp dụng khi chạy lại, còn Recorder dùng cửa sổ Chromium riêng. Xem [Cấu hình chạy trình duyệt](CAU-HINH-CHAY.md).

Nếu chưa mở Studio, hãy [cài đặt và chạy thử](QUICKSTART.md). Bạn có thể [tạo bước bằng kéo thả](STUDIO.md) hoặc ghi lại thao tác trên trang mẫu theo hướng dẫn dưới đây.

## Ghi và chạy lại

1. Nhấn **Ghi thao tác**. Với dự án demo, Studio điền sẵn http://127.0.0.1:8765/practice.html. Cũng có thể nhập URL HTTP(S) của ứng dụng QA được phép thử nghiệm. Nhấn **Bắt đầu ghi**.
2. Trong cửa sổ Chromium riêng, nhập “Bài thử” vào ô, nhấn Lưu rồi giữ Alt và nhấn dòng kết quả. Alt + click tạo kiểm tra hiển thị. Nếu hệ điều hành chặn tổ hợp này, thêm bước Kiểm tra từ giao diện.
3. Quay về tab Studio, chọn **Dừng và xem trước**. Rà từng giá trị, nhấn **Thêm vào bản nháp**. Chỉ case mới được chọn chạy. Có thể đổi tên bước, bổ sung kiểm tra nội dung, sửa selector trước khi bấm **Chạy test**. Xem Kết quả, sau đó Lưu phiên bản và tải cặp JSON từ Tệp dự án.
4. Bước mở dùng ${env.url} khi URL ghi trùng với môi trường đã chọn. Nếu khác, URL được giữ cố định. Đổi thành ${env.url} để chuyển môi trường.

Xem [bộ ghi nâng cao](PHASE-9-15.md) để dùng Shift + nhấn, iframe, tab mới và các thao tác mở rộng.

Chỉ dùng dữ liệu thử. Bộ ghi bỏ qua ô password và một số trường nhạy cảm phổ biến nhưng không thể nhận biết mọi dữ liệu riêng tư trong ô văn bản, URL và thuộc tính HTML. Thao tác ghi tác động trực tiếp lên trang. Không ghi thao tác xuất bản hoặc xóa dữ liệu thật. Không gửi thư mục runs cho người khác.

## Viết case tiếng Việt

Chọn **Viết tiếng Việt** ở dự án mẫu. Khi tắt Gemini, dùng một bước mỗi dòng. Có thể dùng mã phần tử hoặc tên truy cập duy nhất.

```text
Mở trang
Nhập body = Bài thử
Nhấn save
Kiểm tra result = Bài thử
```

Các mẫu khác gồm “Kiểm tra result hiển thị”, “Enter tại body” và “Tiêu đề = Trang chủ”. Dữ liệu trong lệnh nhập hoặc so sánh là chuỗi cố định. Để dùng biến, chỉnh trong bộ dựng sau khi thêm. Xem trước, thêm vào bản nháp rồi chạy. Nếu thiếu phần tử, khai báo trong tab Phần tử trước.

Câu tự do cần GEMINI_API_KEY và GEMINI_MODEL trong môi trường khi khởi động Studio. Tích chọn dùng Gemini riêng trong hộp viết case. Thao tác này gửi mô tả và danh sách mã, tên phần tử. Framework giới hạn hành động, kiểm tra target và hiển thị bản nháp trước khi chạy. Cài đặt này độc lập với tự phục hồi khi chạy. Không đặt khóa API trong cấu hình.

## Dự án, môi trường và suite

- **＋ Dự án** sao chép cấu hình hiện tại vào dự án có lịch sử riêng. Dùng Tệp dự án → Kịch bản mới để bắt đầu bộ khác. Chọn dự án từ thanh trên. URL có mã dự án có thể đánh dấu trang. Truy cập URL gốc luôn mở Mặc định.
- **Cấu hình chạy** cho phép nhập tên môi trường mới, ví dụ UAT, cùng URL. Môi trường mới sao chép các biến từ môi trường đang chọn. Chọn lại trong danh sách để cập nhật. Chỉ các bước tham chiếu biến môi trường mới theo URL này.
- Trong cùng hộp, nhập tên nhóm Smoke, đánh dấu các case, lưu nhóm rồi **Lưu phiên bản**. Khi có suite, nó được ưu tiên hơn danh sách chạy từng case. Chọn “Case đã chọn” để trở về danh sách thủ công. Trên CLI vẫn cần chỉ rõ --suite. Dự án mặc định dùng runs/_studio. Dự án khác dùng runs/_projects/<id>/_studio. Đây là công cụ cục bộ một người dùng, không phân quyền nhiều tài khoản.
- Để chạy CI, xuất flow.json và elements.json cùng thư mục. Ví dụ khi đã tạo UAT và Smoke trong bộ đã xuất, chạy lệnh sau từ thư mục dự án.

```sh
python main.py --engine playwright --config qa/flow.json --suite Smoke --environment UAT --output-dir result
```

## Dashboard và CI/CD

Tab **Tổng quan** tổng hợp job Web đã kết thúc của Studio theo dự án, gồm tỷ lệ lần chạy đạt, số bước lỗi, lượt chọn thay thế, thời gian 24 lần chạy mới nhất, nhóm lỗi và các bước lỗi thường gặp. Nhấn cột hoặc trạng thái để xem chi tiết. Thời gian tính theo tổng thời gian các bước. Phân loại lỗi theo chuỗi thông báo để hỗ trợ tra cứu. Job CLI độc lập không tự đồng bộ vào Studio.

Sau khi chạy, xem report.html, results.json, run.json và junit.xml. Ví dụ smoke cục bộ không cần API key.

```sh
python main.py --config examples/draft/flow.json --engine playwright --output-dir smoke
python scripts/package_studio.py
```

GitHub Actions trong .github/workflows/tests.yml chạy kiểm thử, build giao diện cũ và lưu báo cáo. Sau khi các job đạt, push hoặc chạy thủ công sẽ tạo artifact ZIP. Jenkinsfile dùng checkout scm, cần agent có Python và thư viện hệ thống cho Chromium, plugin Pipeline và JUnit. Cấu hình Jenkins cũ được giữ trong Jenkinsfile.legacy. Các pipeline đóng gói và lưu artifact, không tự triển khai lên máy chủ. Đổi đường dẫn smoke sang bộ test QA của nhóm khi sẵn sàng. Kiểm tra dữ liệu trong examples và repository trước khi phân phối. Bộ đóng gói loại runs, log, .env, cache, môi trường Python và node_modules.

Để chạy bộ regression đầy đủ, cài pytest cùng requirements-all.txt và requirements-smart.txt, chạy python -m playwright install chromium, đặt USERTEST_CHROMIUM theo kết quả python scripts/browser_path.py rồi chạy python -m pytest -q tests. Bài trình duyệt sẽ bỏ qua nếu thiếu biến đường dẫn. Kiểm thử bộ ghi tự động dùng Chromium headless. API Gemini được giả lập. Không có bước đăng bài Facebook trong smoke test.
