# Cài đặt và chạy thử UserTest Studio

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

## Cài hoặc nâng cấp

Dùng Python 3.12, giải nén ZIP vào thư mục có quyền ghi. Lần đầu cần Internet để tải thư viện và Chromium. Không cần Node để dùng giao diện đã kèm theo.

Nếu đang dùng bản cũ, lưu kịch bản, đóng Studio, sao lưu thư mục runs rồi giải nén bản mới vào thư mục riêng. Chép runs vào thư mục UserTest mới trước khi khởi động để giữ các dự án, phiên bản và kết quả. Giữ nguyên bản cũ đến khi đã kiểm tra xong. Không sao chép .venv giữa các thư mục.

- Windows mở **run.bat**.
- macOS hoặc Linux chạy **sh run.sh**.
- Truy cập http://127.0.0.1:8765 nếu trình duyệt không tự mở. Muốn đổi cổng, kích hoạt môi trường rồi chạy `python start.py --port 8766`.

## Chạy thử có cửa sổ

1. Chọn dự án Mặc định và case demo DRAFT nếu bạn đang dùng bản cài mới.
2. Chọn **Cấu hình chạy → Xem chậm · 500 ms → Lưu cấu hình chạy**.
3. Nhấn **Chạy test**. Trên desktop sẽ xuất hiện một cửa sổ riêng. Ví dụ dùng trang lưu nháp cục bộ, không cần tài khoản hoặc API key.
4. Mở **Kết quả** để đọc chi tiết. Nếu giữ cửa sổ, nhấn **Đóng trình duyệt** để hoàn tất lần chạy.

Máy Linux không có màn hình nên giữ chế độ Chạy ẩn. Xem [hướng dẫn trình duyệt](CAU-HINH-CHAY.md) về Firefox, WebKit, kích thước, ảnh, video và lỗi cài đặt.

## Làm việc với dự án

Dùng Lưu phiên bản cho thay đổi flow và phần tử. Dùng Lưu cấu hình chạy cho tùy chọn trình duyệt. Bản nháp chưa lưu chỉ tồn tại trong tab. Xem [Studio](STUDIO.md), [ghi thao tác và quản lý dự án](BAT-DAU.md), [tính năng nâng cao](PHASE-9-15.md).

Chọn Workbench cũ để dùng Selenium, kiểm thử API và hiệu năng. Selenium cần browser và driver phù hợp. Với kiểm thử tải, xác định môi trường QA, số người dùng, thời lượng và ngưỡng trước khi chạy. Không chạy lại khi tiến trình cũ chưa kết thúc.

## Lưu trữ

Studio dùng 127.0.0.1 cho một người sử dụng. Không công khai dịch vụ ra Internet. Thư mục runs lưu cấu hình, log, báo cáo và bằng chứng. Các tệp có thể chứa thông tin riêng tư. Khi đóng server đột ngột, kiểm tra tiến trình còn chạy trước khi khởi động lại. Lịch sử không tự xóa.

## Phát triển

Studio dùng HTML, CSS và JavaScript ở frontend/studio, có thể tải lại trang sau khi sửa. Chỉ phần React của Workbench cũ cần chạy npm ci và npm run build tại frontend/fe-auto. Để kiểm thử đầy đủ, cài pytest và các gói trong requirements-all.txt, requirements-smart.txt, đặt USERTEST_CHROMIUM theo python scripts/browser_path.py rồi chạy python -m pytest -q tests.
