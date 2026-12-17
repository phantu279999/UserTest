# Phase 5 — Suite, tag và lịch sử kết quả

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

Với schema v2, khai báo `suites` ở cấp gốc:

```json
"suites": {"smoke": ["AUTH-001", "AUTH-002"]}
```

Mỗi case dùng `metadata.tags`, ví dụ `["smoke", "web"]`. Suite chọn danh sách thay cho run mặc định; include/exclude tiếp tục lọc danh sách đó trước khi mở rộng dataset.

```bash
python main.py --config cases-v2.json --suite smoke --include-tag web --exclude-tag slow --history
```

Có thể lặp include-tag/exclude-tag nhiều lần. Include dùng OR (khớp ít nhất một tag); exclude luôn loại case khớp. Thứ tự suite được giữ, ID trùng được gộp. Không có case phù hợp hoặc ID không tồn tại là lỗi, không báo thành công giả. JSON cũ phải migrate sang v2 trước khi dùng bộ lọc. `--validate-only` cũng kiểm tra selection, không tạo browser/thư mục kết quả.

`--history` tạo thư mục con riêng với UTC timestamp và hậu tố ngẫu nhiên. Không truyền cờ này thì giữ hành vi cũ ghi đè báo cáo tại output-dir. CLI in đường dẫn kết quả. Mỗi lần chạy hoàn tất có report.html, results.json, CSV và run.json ghi cấu hình chọn, danh sách execution IDs và exit code sau cleanup. run.json không sao chép request body hay giá trị biến. Lỗi cấu hình trước khi chạy hoặc lỗi runner nghiêm trọng có thể chưa tạo báo cáo.

Selenium Web thuần dùng đúng cấu hình đã compile/lọc, không đọc lại file gốc để bỏ mất selection. API/mixed runner tiếp tục dùng cấu hình đã compile.

## CI

`.github/workflows/tests.yml` chạy pytest trên Python 3.12 và build frontend trên Node 22 khi push/pull request, lưu JUnit artifact kể cả khi test lỗi. Cần đưa toàn bộ thư mục dự án (bao gồm .github) vào repository GitHub. Workflow được cung cấp nhưng chưa chạy trên GitHub trong phiên này. Chưa chứng nhận Python 3.14.

## Phạm vi

Đây là phần chọn suite/tag, giữ lịch sử và cấu hình CI của phase 5. Studio hiện có dashboard lịch sử. Xem PHASE5-PARALLEL.md về chạy song song. Không nên bật song song trước khi có quản lý session và dữ liệu riêng.
