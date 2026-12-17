# Kế hoạch tối ưu Web, Frontend, API và Performance API

Ghi chú lịch sử của giai đoạn này. Hành vi hiện tại của Studio được mô tả trong [Cấu hình chạy](../CAU-HINH-CHAY.md) và [hướng dẫn 0.15.1](../QUICKSTART.md).

## Mục tiêu và cách đo

Manual tester cần mở một giao diện, chọn loại test, nhập thông tin, kiểm tra, chạy và xem lỗi mà không phải viết Python. Mục tiêu pilot: tạo API test đầu tiên dưới 10 phút sau cài đặt; đổi engine Web không sửa nghiệp vụ; mọi lần chạy có trạng thái và báo cáo tìm được sau khi mở lại ứng dụng. Đây là mục tiêu cần đo với người dùng, chưa phải số liệu đã đạt.

## Ưu tiên 0 — Luồng sử dụng thống nhất (đã triển khai trong bản này)

- Workbench ba tab Web/Frontend, API chức năng và Performance API.
- Form Web cho mở trang, điền dữ liệu, nhấn, kiểm tra title; Selenium/Playwright lựa chọn riêng.
- Form API cho method, URL, headers, JSON body, expected status, kiểm tra trường JSON.
- Form performance cho host/path, mức tải, thời lượng, ngưỡng p95 và tỷ lệ lỗi.
- Kiểm tra cấu hình ở backend trước khi chạy, hiển thị lỗi ngay trên UI.
- Chạy bất đồng bộ, xem log và mở report HTML. Một job tại một thời điểm để tránh vô tình cộng tải.
- Lưu config và báo cáo theo job ID; lịch sử khôi phục từ job.json khi mở lại.
- Import JSON vào chế độ nâng cao và export JSON từ form. Không tự suy đoán/chuyển ngược mọi schema thành form.
- Giữ builder cũ cho shared objects/flows; giữ CLI, suite/tag và parallel hiện có.
- Bundled frontend dist: người dùng không cần Node để dùng bản ZIP.
- setup.bat/setup.sh và start.py; dependency trực tiếp thay thế danh sách thư viện gián tiếp cũ. Không còn pin cffi 1.16.0.

## Ưu tiên 1 — Mở rộng trải nghiệm sau pilot

1. Form suite/case/dataset nhiều dòng, editor object/flow trong cùng workbench; hiện builder nâng cao còn là màn riêng.
2. Form API nhiều request và extract/token; hiện luồng nhiều request/mixed đã chạy được qua import JSON.
3. Performance dataset riêng user, login/setup, token correlation, load shape và ngưỡng từng endpoint; hiện tải tĩnh và ngưỡng tổng.
4. Web assertion URL/text/visible, recorder và locator picker trong workbench; runner đã có nhiều capability nhưng form nhanh hiện chỉ có title.
5. Dừng job có kiểm soát, giới hạn deadline và dọn process tree trên Windows/Linux.
6. Che secret trong cấu hình/log và secret provider; hiện cấu hình job lưu nguyên bản ở máy.

Ưu tiên 1 chưa triển khai trong bản này. Các mục cần kiểm thử Windows và UI/browser thật trước khi công bố hoàn tất.

## Ưu tiên 2 — Vận hành ổn định

- Windows Python 3.14, Linux Python 3.12/3.14; kiểm tra cài mới, CLI, backend, browser Selenium/Playwright và load test.
- Pin/lock dependency theo nền tảng sau khi ma trận trên đạt, thay vì freeze toàn bộ môi trường tùy ý.
- Chạy pilot với manual tester: tạo test, cố ý nhập JSON sai, tìm bước lỗi, sửa và chạy lại; ghi thời gian và điểm mắc kẹt.
- Dashboard so sánh lịch sử/flaky cases và performance trend; chưa có trong bản hiện tại.

## Nguyên tắc phân loại

Nghiệp vụ/case không gắn cứng engine. Web/API/performance là chế độ tác nghiệp; tags/suite, dataset và environment giữ mô hình độc lập. Form cơ bản ít trường; chức năng chuyên sâu dùng JSON/CLI cho tới khi có editor tương ứng.

## Kết quả xác minh bản này

- 75 kiểm thử backend/integration đạt: gồm workbench API, workbench Locust, token/origin, lịch sử và các khả năng runner trước đó.
- TypeScript + Tailwind + Vite production build đạt; UI/CSS được đóng gói cục bộ, không phụ thuộc CDN.
- Pip dry-run wheel Windows x64/CPython 3.14 cho requirements-all.txt đạt. Đây chưa phải xác minh runtime/browser trên Windows.
- Chưa chạy test tương tác UI trên trình duyệt thật trong phiên này.
