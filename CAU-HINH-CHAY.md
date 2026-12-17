# Chọn trình duyệt và xem test chạy

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

## Xem từng thao tác

1. Mở dự án, chọn **Kịch bản** và chọn Playwright hoặc Patchright ở cột trái.
2. Nhấn **Cấu hình chạy** trên thanh công cụ.
3. Nhấn **Xem chậm · 500 ms**. Studio bỏ dấu chọn **Chạy ẩn (Headless)** và đặt độ trễ 500 ms. Có thể gõ 1000 để quan sát chậm hơn.
4. Nếu cần xem trang khi lỗi, chọn **Giữ cửa sổ khi test lỗi**. Nhấn **Lưu cấu hình chạy** rồi **Chạy test**.
5. Cửa sổ kiểm thử mở trên máy chạy Python. Nếu đã chọn giữ cửa sổ, đóng các tab kiểm thử hoặc nhấn **Đóng trình duyệt** trong tab **Kết quả**. Chờ job kết thúc trước khi mở video hoặc chạy case khác.

**Lưu cấu hình chạy** có hiệu lực ngay cho lần chạy tiếp theo của dự án. **Lưu phiên bản** lưu riêng kịch bản và kho phần tử. Thay đổi môi trường hoặc nhóm test có nút lưu riêng. Hãy lưu phần trình duyệt trước vì các nút lưu khác cũng đóng hộp thoại. Đổi engine trong cột trái áp dụng cho phiên làm việc hiện tại.

## Tùy chọn

| Trường | Mặc định Studio | Cách sử dụng |
|---|---|---|
| Trình duyệt | Chromium | Playwright có thêm Firefox và WebKit. Studio giới hạn Patchright ở Chromium |
| Chạy ẩn | Tắt trên desktop | Linux thiếu DISPLAY và WAYLAND_DISPLAY mặc định bật. Máy không có màn hình nên chạy ẩn |
| Độ trễ | 0 ms | 0–60.000 ms. Dùng slow_mo của engine để quan sát thao tác |
| Thời gian chờ | 30 giây | 1–3.600 giây cho từng thao tác, không phải tổng thời gian cả suite |
| Chiều rộng, chiều cao | 1280 × 720 px | Vùng nội dung và screen mô phỏng. Rộng 320–7680, cao 240–4320. Không thay đổi thiết lập màn hình hệ điều hành |
| Phóng to cửa sổ | Tắt | Chỉ Chromium có cửa sổ. Trình duyệt dùng kích thước do hệ điều hành cấp, bỏ qua kích thước cố định. Tùy trình quản lý cửa sổ |
| Giữ khi lỗi | Tắt | Chờ ở cuối lần chạy nếu có case thất bại. Trang có thể đã đổi sau teardown. Dùng breakpoint để xem đúng bước |
| Giữ sau mọi lần chạy | Tắt | Chờ cả khi đạt và khi lỗi, bao gồm cả tác dụng của Giữ khi lỗi |
| Chụp ảnh khi lỗi | Tắt | Lưu failure-N.png khi có trang đang mở. Mỗi bước thất bại có thể có một ảnh |
| Ghi video từng tab | Tắt | Tạo WebM theo từng trang. Tệp hoàn tất khi đóng browser context. Video có thể nhỏ hơn viewport |

Khi bật chạy ẩn, Studio bỏ chọn giữ cửa sổ và phóng to. Bật **Nâng cao → Lưu trace và sự kiện** để có thêm trace.zip và events.json. Tùy chọn này tách khỏi hai công tắc ảnh và video. Trace tự chứa snapshot và hình ảnh của Playwright. Dữ liệu trên trang, nội dung nhập và phản hồi mạng có thể xuất hiện trong các tệp. Dùng dữ liệu QA được phép lưu và giới hạn người có thể đọc thư mục runs.

## Vị trí lưu

- Dự án Mặc định dùng `runs/_studio/browser.json`.
- Dự án khác dùng `runs/_projects/<id>/_studio/browser.json`.
- Từng lần chạy giữ bản chụp cấu hình trong `runs/<job-id>/browser.json`, đồng thời ghi vào job.json và run.json. Tab Kết quả cho biết trình duyệt, kích thước, độ trễ và thời gian chờ đã dùng.
- Các tệp flow.json và elements.json vẫn dùng chung được giữa máy cá nhân và CI. Cấu hình trình duyệt lưu cục bộ, không kèm theo khi xuất hoặc khôi phục phiên bản case. Dự án mới có mặc định riêng.

## Cài trình duyệt

setup.bat và setup.sh cài Chromium cho Playwright và Patchright. Nếu cần Firefox hoặc WebKit, dùng Python trong môi trường đã cài UserTest. Chỉ cần cài những trình duyệt sẽ dùng.

Windows PowerShell

```powershell
.\.venv\Scripts\python -m playwright install firefox webkit
```

Linux và macOS

```sh
.venv/bin/python -m playwright install firefox webkit
```

Nếu thiếu bộ ghi WebM, chạy `python -m playwright install ffmpeg` hoặc `python -m patchright install ffmpeg` theo engine trong môi trường đã kích hoạt. Binary Chromium bên ngoài qua USERTEST_CHROMIUM phải hỗ trợ giao diện nếu muốn mở cửa sổ. Firefox và WebKit không dùng biến này. Recorder luôn mở Chromium riêng và không dùng cấu hình chạy lại.

## Chạy bằng CLI và CI

Playwright và Patchright trên CLI mặc định Chromium chạy ẩn, độ trễ 0, timeout 10 giây. Không tự đọc cấu hình Studio. CI có thể tiếp tục chạy lệnh cũ. Muốn xem trên desktop, dùng tệp ví dụ hoặc sao chép browser.json của dự án.

```sh
python main.py --engine playwright --config examples/draft/flow.json --browser-settings examples/browser-visible.json --history
```

Với tệp cấu hình, timeout của tệp được ưu tiên. Tệp chỉ dùng với một worker. Bỏ --browser-settings khi chạy song song. Nếu dùng cấu hình có giữ cửa sổ từ CLI, đóng cửa sổ kiểm thử để tiến trình kết thúc. Không dùng chế độ giữ trên máy CI. Tùy chọn --evidence của CLI khi không truyền tệp vẫn giữ cách ghi trước đây bằng CDP và FFmpeg nếu khả dụng. Selenium tiếp tục dùng --driver chrome hoặc chrome_headless. Các bài API thuần và hiệu năng không mở trình duyệt.

## Khắc phục nhanh

- **Không thấy cửa sổ** — Kiểm tra tóm tắt bên trái, tắt Chạy ẩn, lưu và chạy lại. Kiểm tra máy chạy Studio có desktop và không dùng Chromium chỉ chạy ẩn.
- **Không chọn được Firefox hoặc WebKit** — Chuyển engine sang Playwright. Nếu báo thiếu executable, cài trình duyệt trong đúng môi trường Python.
- **Đang chờ dù đã có báo cáo** — Nếu giữ cửa sổ, chọn Kết quả → Đóng trình duyệt. Nếu đang dừng tại breakpoint, nhấn Tiếp tục hoặc Dừng trong debugger.
- **Một tab khác thay đổi cấu hình** — Mở lại Cấu hình chạy, kiểm tra rồi lưu lựa chọn mong muốn.
