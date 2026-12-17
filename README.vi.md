# UserTest Studio

[English](README.md) · [Cài đặt](QUICKSTART.md) · [Tùy chọn trình duyệt](CAU-HINH-CHAY.md)

UserTest giúp tester viết kịch bản bằng cách kéo thả, ghi thao tác hoặc nhập từng bước bằng tiếng Việt. Cùng một kịch bản có thể chạy trên giao diện, bằng Python hoặc trong quy trình kiểm thử tự động trên GitHub.

## Hãy thử tình huống bấm nhầm nút

Trong trang mẫu, nút **Xóa** đang dùng ID cũ của nút **Lưu nháp**. Nếu chỉ tìm theo ID, công cụ có thể bấm nhầm. UserTest kiểm tra thêm tên nút và phạm vi hộp thoại, sau đó đối chiếu nội dung đã lưu với dữ liệu nhập vào.

1. Dùng Python 3.12. Trên Windows, mở `run.bat`. Trên Linux hoặc macOS, chạy `sh run.sh` trong thư mục dự án. Lần đầu cần mạng để cài đặt.
2. Mở [Studio](http://127.0.0.1:8765). Giữ nguyên case **DRAFT** và để AI ở **Tắt**.
3. Nếu muốn quan sát, chọn **Cấu hình chạy → Xem chậm · 500 ms → Lưu cấu hình chạy**.
4. Nhấn **Chạy test** rồi mở **Kết quả**. Hai dòng dữ liệu tạo thành hai lượt chạy, mỗi lượt bốn bước. Cả tám bước đều phải đạt.

Ở bước 3, dòng `save: role` cho biết công cụ tìm thấy nút bằng vai trò và tên. Ở bước 4, `result: selector 2` cho biết công cụ dùng cách tìm dự phòng để đọc kết quả. [Xem kết quả mẫu](examples/draft/sample-report/results.json).

## Hai tệp cần biết

| Bạn muốn thay đổi gì? | Mở tệp nào? |
|---|---|
| Thứ tự thao tác, nội dung nhập, kết quả mong đợi | [flow.json](examples/draft/flow.json) |
| Cách tìm ô nhập, nút và vùng hiển thị kết quả | [elements.json](examples/draft/elements.json) |

Ví dụ, khi đổi vị trí nút Lưu nháp, bạn có thể sửa phần tử `save` một lần. Các bước có `"target": "save"` đều dùng định nghĩa mới.

## Học theo công việc

| Việc cần làm | Hướng dẫn |
|---|---|
| Cài mới, nâng cấp hoặc giữ lại dự án cũ | [Cài đặt nhanh](QUICKSTART.md) |
| Tạo case đầu tiên và khôi phục bản đã lưu | [Thực hành trên Studio](STUDIO.md) |
| Hiện cửa sổ, chỉnh tốc độ, lưu ảnh và video | [Cấu hình chạy](CAU-HINH-CHAY.md) |
| Sửa XPath, xử lý lỗi role/name, xuất checklist | [Viết và quản lý test case](HUONG-DAN.md) |
| Ghi thao tác, viết tiếng Việt, chia nhóm test và xem báo cáo | [Sử dụng theo dự án](BAT-DAU.md) |
| Dùng biến, vòng lặp, Excel, debug và SDK Python | [Hướng dẫn nâng cao](PHASE-9-15.md) |
| Đọc mã nguồn và chạy bộ kiểm thử | [Thiết kế và kiểm thử bằng tiếng Anh](docs/engineering.md) |

## Trước khi dùng trên hệ thống thật

Studio chạy trên máy cá nhân. Hãy bắt đầu với môi trường QA và dữ liệu giả. Các thao tác ghi và chạy lại có thể thay đổi dữ liệu trên trang. Không đưa thư mục `runs/`, tệp .env, video, trace hoặc dữ liệu khách hàng lên GitHub. Kiểm tra nội dung trước khi bật AI hoặc chia sẻ cấu hình.

Thông tin tác giả và ghi nhận dự án gốc nằm trong [README tiếng Anh](README.md#credits).
