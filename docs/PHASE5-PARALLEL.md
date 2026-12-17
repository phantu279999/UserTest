# Phase 5 — Chạy song song theo case

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md). Chỉ dùng --browser-settings với một worker.

```bash
python main.py --config cases-v2.json --workers 4 --history
python main.py --config cases-v2.json --engine playwright --workers 2 --history
```

Mặc định workers=1 giữ cách chạy cũ. Khi workers>1, mỗi execution case (bao gồm mỗi dòng dataset) chạy trong một Python process riêng, có context biến và browser riêng. Browser được đóng bằng lifecycle CLI của worker. API thuần không mở browser. Thứ tự bước trong case không đổi; báo cáo tổng giữ thứ tự case cấu hình, dù thứ tự hoàn tất khác nhau.

Báo cáo tổng nằm tại output-dir; mỗi worker có thư mục `cases/0001`, `cases/0002`... chứa báo cáo và worker.log. run.json của lần chạy tổng ghi workers. Dùng --history để tránh ghi đè lịch sử. Lỗi startup/cleanup worker khiến kết quả tổng thất bại; không lấy lại results.json cũ để báo Passed.

## Điều kiện sử dụng

Các case phải độc lập. Process/session riêng không cách ly dữ liệu trên hệ thống được test: không dùng chung tài khoản đang bị thay đổi, đơn hàng hay bản ghi nếu có xung đột. Không có suy luận dependency hoặc thứ tự hoàn tất giữa case. Chọn workers theo tài nguyên máy/Grid; không tự tăng số worker. Chưa có distributed scheduler hay hủy toàn bộ run theo deadline. Timeout hiện vẫn là timeout thao tác/socket, không phải thời gian tối đa của process. Khi ngắt tiến trình đột ngột, chưa bảo đảm dọn mọi child/browser.

Framework tạo config tạm riêng cho child và xóa sau khi child kết thúc. Không ghi request body vào run.json, nhưng log/báo cáo chưa có cơ chế che secret toàn diện. Phiên bản Python của child là chính interpreter dùng để chạy CLI.

## Xác minh

Test tích hợp khởi chạy hai process Python thật, hai HTTP request phải đồng thời tới barrier tại server localhost mới được trả response; kiểm tra thứ tự và báo cáo gộp. Có test không tái sử dụng báo cáo Passed cũ khi worker lỗi. Browser song song và Windows/Python 3.14 chưa được kiểm chứng trong phiên này.
