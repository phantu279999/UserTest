# Tạo và lưu test case bằng giao diện

[Trang chủ tiếng Việt](README.vi.md) · [English](README.md)

Nếu chưa cài đặt, hãy làm theo [hướng dẫn chạy thử](QUICKSTART.md). Khi Studio mở, bạn có thể dùng ngay dữ liệu mẫu.

## Đọc kết quả đầu tiên

1. Chọn **DRAFT**, giữ Gemini ở **Tắt** và nhấn **Lưu phiên bản** để có thể quay lại bản gốc.
2. Muốn nhìn thấy trình duyệt, chọn **Cấu hình chạy → Xem chậm · 500 ms → Lưu cấu hình chạy**.
3. Nhấn **Chạy test** rồi mở **Kết quả**. Hai bộ dữ liệu tạo ra tám bước. Cả tám bước đều phải đạt.
4. Ở bước 3, `save: role` cho biết Studio tìm được **Lưu nháp** bằng vai trò và tên dù ID cũ đã chuyển sang nút **Xóa**. Ở bước 4, `result: selector 2` cho biết Studio dùng XPath dự phòng.
5. Thử áp dụng đề xuất cho `body` và `save`. Mở **Phần tử** để xem `data-testid` mới, chạy lại rồi nhấn **Lưu phiên bản** nếu kết quả đúng.

## Tạo case của bạn

1. Vào **Tệp dự án → Kịch bản mới**. Nhập URL trang thử nghiệm và tiêu đề mong đợi.
2. Mở **Phần tử → ＋**. Đặt mã dễ nhớ như `editor.save`. Điền cách tìm nút theo bảng bên dưới.
3. Kéo **Nhấn** lên trước bước kiểm tra. Chọn `editor.save` và đặt tên bước là **Lưu bản nháp**. Có thể bấm để thêm bước ở cuối rồi dùng ↑ ↓ để đổi thứ tự.
4. Kiểm tra lại môi trường, dữ liệu và các case đã chọn. Nhấn **Kiểm tra** để phát hiện lỗi cấu hình. Nhấn **Chạy test** để thực hiện các case trong phạm vi đã chọn.
5. Xem **Kết quả**, sau đó nhấn **Lưu phiên bản**. Muốn dừng lại khi lỗi, xem [cấu hình trình duyệt](CAU-HINH-CHAY.md).

## Vì sao có lỗi `button_ontap: role and name required together`?

Mã `button_ontap` là tên bạn đặt trong dự án. Trường **Tên truy cập chính xác** là tên trình duyệt đọc được trên trang, thường là chữ trên nút hoặc giá trị `aria-label`. Hai tên này có thể khác nhau.

| Cách tìm | CSS / XPath | Vai trò | Tên truy cập chính xác |
|---|---|---|---|
| Chỉ dùng XPath | `xpath=//*[@id="top"]/header/nav/button[3]` | Để trống | Để trống |
| Dùng vai trò và tên | Để trống | `button` | `Ôn tập` |
| Kiểm tra thêm tên khi dùng XPath | `xpath=//*[@id="top"]/header/nav/button[3]` | `button` | `Ôn tập` |

Nếu đã nhập XPath và chỉ điền `button`, hãy xóa giá trị ở **Vai trò** hoặc nhập thêm tên thật của nút. **Ôn tập** chỉ là ví dụ. Nhấn **Kiểm tra** lại sau khi sửa.

## Chia sẻ và khôi phục

- Trong **Tệp dự án**, tải cả `flow.json` và `elements.json`. Khi nhập, chọn đồng thời hai tệp theo [mẫu](examples/draft). Muốn xuất checklist CSV, xem [hướng dẫn dòng lệnh](HUONG-DAN.md).
- Trong **Phiên bản → Xem thay đổi**, nạp mốc cũ để xem trong bản nháp. Nhấn **Lưu phiên bản** nếu muốn giữ bản khôi phục. Khi nhập hoặc khôi phục, AI sẽ tắt.
- Nếu tab khác vừa lưu, hãy xuất hai tệp đang chỉnh trước khi tải lại và hợp nhất thay đổi.

## Dữ liệu và lịch sử

- Bản nháp nằm trong tab cho tới khi lưu. Mỗi lần lưu tạo cặp flow.json và elements.json cùng changes.json trong `runs/_studio/<id>`. Không ghi đè hai tệp đã nhập từ ổ đĩa.
- Mỗi lần chạy lưu bản cấu hình, báo cáo, kết quả và healing.json trong `runs/<id>`. Kết quả hiển thị các lần chạy Web trong 50 job gần nhất của dự án. Kết quả cũ còn trên đĩa. Chỉ duyệt đề xuất khi flow và phần tử tương ứng vẫn trùng bản đã chạy.
- Cờ CLI --update-elements ghi đè catalog sau khi tất cả bước thành công và có selector ổn định mới. Bản cũ nằm trong .usertest-history cạnh catalog. Trong Studio, người dùng duyệt thay đổi trước khi lưu. Không tự động ghi tên do AI chọn.
- Dùng môi trường QA và dữ liệu thử. Cấu hình, dataset, kết quả và lịch sử có thể chứa nội dung nhập vào. Không đưa API key vào JSON hoặc gửi thư mục runs khi chia sẻ dự án.

## Gemini và điểm kiểm tra

Cài requirements-smart.txt, đặt GEMINI_API_KEY và GEMINI_MODEL trong môi trường của tiến trình trước khi mở Studio. Chọn mô hình mà tài khoản của bạn hỗ trợ. Bật quyền trên từng phần tử, điền prompt, chọn chế độ trong Kịch bản. Không cần Gemini cho fallback CSS, XPath hoặc role.

| Chế độ | Khi hết thời gian tìm nút |
|---|---|
| Tắt | Bước thất bại, không gọi mạng AI |
| Chỉ đề xuất / --gemini-suggest | Có thể duyệt gợi ý trong Kết quả. Bước vẫn thất bại |
| Tự chọn có điều kiện / --gemini-auto | Chỉ bấm khi đạt đủ 100 điểm và kiểm tra lại trước hành động |

Chỉ áp dụng cho click khi allow_ai bằng true và có prompt. Gửi mô tả cùng tối đa 40 nhãn nút, dùng aria-label hoặc chữ hiển thị dài không quá 80 ký tự trong scope, hoặc toàn trang nếu thiếu scope. Nhãn có thể chứa nội dung riêng tư. Gemini chỉ trả chỉ số. Lỗi API, chỉ số không hợp lệ hoặc không đủ điều kiện đều không dẫn tới thao tác tự động.

Điểm là quy tắc nội bộ, không phải xác suất đúng. 40 điểm cho nút duy nhất có tên truy cập khớp, hiển thị và bật. Thêm 30 nếu role đã khai báo là button và tên thuộc aliases được tester duyệt. Thêm 15 nếu có data-testid, data-test hoặc id duy nhất. Thêm 15 nếu đã giới hạn scope. Điểm fallback cục bộ là 95 khi có đối chiếu role và name, 70 khi chỉ dùng selector dự phòng. Các điểm này dùng để giải thích cách chọn, không thay cho assertion.

Ví dụ thử trên bản sao của demo, đổi name của save thành “Lưu bản nháp”, đặt aliases là ["Lưu nháp"], giữ scope, bật allow_ai và dùng prompt “Save draft”. Nếu Gemini chọn đúng nút, chế độ đề xuất cho phép duyệt tên. Chế độ tự chọn có thể bấm trong cùng lần chạy. Khi duyệt tên mới, kiểm tra lại bằng Gemini tắt. Tránh bật tự chọn cho hành động có hậu quả thật như thanh toán, xuất bản, xóa. Mỗi click chỉ thực hiện một lần.

## Kiểm thử và phạm vi

Cài thêm pytest, đặt USERTEST_CHROMIUM trỏ đến Chromium. Chạy python -m pytest -q tests. Nếu thiếu đường dẫn, các bài mở trình duyệt sẽ bỏ qua. SDK Gemini được kiểm thử với phản hồi HTTP giả lập. Chưa xác minh với tài khoản thật. Hai tệp Facebook là dữ liệu tham chiếu, chưa chạy trực tiếp trong Studio. Các luồng có điều kiện đặc thù cần chuyển sang schema v2 và bổ sung adapter.
