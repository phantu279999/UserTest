# Giao diện UserTest

Studio được phục vụ trực tiếp từ frontend/studio qua python start.py. Trình duyệt dùng studio.js để tải và lưu tùy chọn của dự án qua /api/browser. Server kiểm tra kiểu và giới hạn bằng src/core/browser_settings.py trước khi chuyển tùy chọn vào tiến trình chạy. Xem [Cấu hình chạy](../CAU-HINH-CHAY.md).

Workbench cũ tại /workbench dùng bản React đóng gói sẵn ở frontend/fe-auto/dist. Sau khi sửa mã nguồn React, chạy npm ci và npm run build trong frontend/fe-auto. Không cần build React khi chỉ sửa Studio.
