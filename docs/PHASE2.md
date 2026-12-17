# Phase 2 — Schema và cấu hình chạy

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

Thêm `src/core/schema.py` làm lớp chuyển đổi độc lập với thao tác Selenium.

## Chuyển case cũ

```bash
python -m src.core.schema config_actions.json cases-v2.json
python main.py --config cases-v2.json --validate-only
python main.py --config cases-v2.json --driver chrome
```

Không ghi đè tệp đích đã tồn tại. JSON cũ vẫn chạy trực tiếp.

## Mô hình v2

- `schema_version`: 2.
- `cases`: danh sách case có `id`, `name`, `metadata`, `steps`.
- `metadata`: module, tags, priority, target để lưu phân loại; chưa cung cấp bộ lọc CLI.
- Mỗi step có ID duy nhất trong case, cùng các trường action hiện có.
- `run`: danh sách case ID.
- `environments`: ánh xạ tên môi trường sang biến; chọn bằng `--environment qa` hoặc `default_environment`.
- `datasets`: ánh xạ tên dataset sang danh sách object; case tham chiếu bằng `dataset`.
- Biến `${env.url}`, `${data.username}` được thay trước khi chạy. Thiếu biến là lỗi; chuỗi chỉ chứa một biến giữ nguyên kiểu dữ liệu của biến.
- Mỗi dòng dữ liệu tạo một kết quả case riêng `CASE[1]`, `CASE[2]`.

Ví dụ trong `examples/schema-v2.json`. Không đặt secret trực tiếp trong cấu hình; secret provider chưa được triển khai.

## Giới hạn

Frontend vẫn soạn JSON cũ. V2 hiện dùng CLI; chưa có editor metadata/profile, JSON Schema tiêu chuẩn hay cách ly session. Adapter đa engine, quản lý secret và tag filtering là các bước tiếp theo. Không thay đổi engine Selenium của phase 1.
