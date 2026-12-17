# Phase 3 — Case Builder và đối tượng dùng chung

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

Mở frontend bằng `npm ci` và `npm run dev` trong `frontend/fe-auto`.

Trong màn hình các bước, mở **Đối tượng dùng chung**, thêm tên như “Ô tài khoản”, chọn kiểu locator và nhập locator. Tại bước input/click, chọn tên đối tượng thay vì viết lại locator. Sửa đối tượng tại kho sẽ áp dụng cho mọi bước tham chiếu. Xuất JSON rồi chạy:

```bash
python main.py --config config.json --validate-only
python main.py --config config.json --driver chrome
```

JSON có thêm `objects` ở cấp gốc. Bước tham chiếu bằng `target`; kéo thả có thể dùng `target_2` qua JSON. Không được khai báo đồng thời target và locator trực tiếp. Assertion cũng có thể dùng target qua JSON. Runner giải tham chiếu trên bản sao, không sửa cấu hình gốc. JSON v2 cũng hỗ trợ objects; khi chuyển đổi từ JSON cũ, locator được giải thành giá trị trực tiếp.

Giao diện thêm tên tiếng Việt cho các action thường dùng và cảnh báo thiếu URL/dữ liệu hoặc locator của đối tượng. Validator CLI vẫn là nguồn kiểm tra đầy đủ trước thực thi.

Giới hạn: đây là phần Case Builder và object repository của MVP, chưa hoàn thành toàn bộ phase 3 trong kế hoạch ban đầu. Chưa có action nghiệp vụ ghép nhiều bước, backend Run trực tiếp, báo cáo HTML, import cấu hình hay lưu tự động bản nháp. Cần xuất JSON trước khi tải lại trang. Frontend vẫn dùng cấu trúc case cũ; v2 chạy qua CLI. Chưa kiểm tra tương tác UI hoặc browser thật; đã kiểm tra build và hồi quy backend.
