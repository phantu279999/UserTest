# Phase 3 — Action nghiệp vụ và báo cáo

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

## Giao diện

Soạn các bước trong case rồi nhấn **Lưu các bước thành action nghiệp vụ**, nhập tên duy nhất. Ở case khác, thêm bước, chọn loại `call` và chọn action đã lưu. Action là bản chụp các bước lúc lưu; sửa case gốc không tự sửa flow đã lưu. Xuất JSON trước khi tải lại trang. Trình soạn chưa hỗ trợ sửa/xóa flow hoặc nhập tham số; các thao tác đó thực hiện qua JSON.

## JSON

Khai báo `flows` ở cấp gốc, mỗi tên ánh xạ tới danh sách bước:

```json
{
  "flows": {
    "open_page": [{"type": "get_domain", "value": "${args.url}"}]
  },
  "run": ["demo"],
  "demo": {"action": [{"type": "call", "flow": "open_page", "args": {"url": "about:blank"}}]}
}
```

Hỗ trợ JSON cũ và v2. Với v2, bước call vẫn cần ID; các bước con có ID sinh từ ID call. Biến args được thay trước env/data. Có thể gọi flow lồng nhau; chu trình gọi và độ sâu vượt 20 bị từ chối. Thiếu flow/tham số báo lỗi trước khi mở browser. Flow có thể tham chiếu object repository như các bước thông thường. Không đặt locator/target trên bước call; đặt chúng trong các bước con.

## Báo cáo

Sau mỗi lần chạy, mở `log/report.html` hoặc `report.html` trong thư mục `--output-dir`. Báo cáo dùng HTML độc lập, không cần mạng, gồm tổng số bước PASSED/FAILED/SKIPPED và chi tiết từng bước, thời gian, thông báo expected/actual. Các số tổng là số bước, không phải số case. Kết quả JSON/CSV vẫn được giữ.

Giới hạn: chưa có screenshot/video, biểu đồ lịch sử, backend chạy từ UI hoặc kiểm chứng browser thật. Lỗi cấu hình trước khi thực thi được in trên CLI, chưa tạo report HTML. Các file báo cáo ghi đè ở mỗi lần chạy cùng thư mục. Secret chưa được che tự động.
