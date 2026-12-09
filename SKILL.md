---
name: cat-imposer
description: Hỗ trợ bình bản PDF trên tờ in lớn bằng engine Cat Imposer. Dùng khi người dùng yêu cầu bình bản, tính lưới, chọn PDF nhiều trang hoặc PDF đơn lẻ, đặt front/back, tự sinh back N+1 hoặc kiểm tra kết quả bình bản.
---

# Cat Imposer

## Phạm vi

Dùng engine `scripts/impose.py` và các module `scripts/core/` đã đóng gói cùng skill. Đây là bản sao độc lập; không tự sửa engine, PDF nguồn hoặc file cấu hình của người dùng. Không suy đoán quy tắc catalog, đóng ghim, đóng keo hay tay sách. Chỉ sử dụng chức năng khi user yêu cầu và môi trường cho phép.

Trước khi chạy, thu thập thông số còn thiếu: đường dẫn nguồn, thư mục đầu ra, khổ tờ và trang (mm, rộng × cao), grid (cột × hàng), gap X/Y, bleed, dấu cắt, sơ đồ front và yêu cầu back. Hỏi user khi thiếu dữ liệu hoặc ý đồ không rõ; không tự thêm trang trống hoặc tự thay hướng, lưới, kích thước hay cách lật.

Khi user muốn nhập trực quan hoặc tạo lệnh, giới thiệu `assets/tao-lenh.html` và cung cấp đường dẫn tuyệt đối tới `scripts/impose.py` của skill cùng thư mục nguồn và kết quả bên ngoài skill. File HTML dùng `assets/tao-lenh.js`, chạy offline và chỉ tạo lệnh PowerShell; user tự sao chép và chạy. Không gửi nội dung PDF hay dữ liệu nhập qua mạng. Kiểm tra tham số và cảnh báo trước khi dùng lệnh; hiển thị sơ đồ back chỉ là dự kiến, không thay thế kiểm tra PDF thực tế.

Khi user yêu cầu mở giao diện, tự tìm `assets/tao-lenh.html` từ thư mục skill đang được sử dụng. Nếu phiên làm việc có quyền mở ứng dụng trên máy của user, mở file đó bằng browser mặc định theo cơ chế môi trường hỗ trợ; trên Windows có thể dùng `Invoke-Item -LiteralPath` với đường dẫn tuyệt đối đã xác định. Sau đó cung cấp đường dẫn đầy đủ tới `scripts/impose.py` để user dán vào giao diện; hỏi thư mục nguồn và kết quả nếu chưa biết. Không yêu cầu user tự tìm trong `assets`. Nếu không thể mở browser cục bộ, thông báo rõ và cung cấp đường dẫn chính xác hoặc lệnh mở file phù hợp; không khẳng định đã mở khi chưa xác nhận.

## Quy trình

1. Xác định đường dẫn tuyệt đối tới thư mục skill đang được nạp; đọc `references/tham-so-cli.md` và `references/quy-tac-binh-ban.md` khi cần. `references/huong-dan-ai.md` và `references/work-ai.md` là bản sao hướng dẫn dự án gốc; các lưu ý điều chỉnh trong hai reference chuyên biệt và SKILL này được ưu tiên khi áp dụng bản đóng gói.
2. Kiểm tra Python, PyMuPDF và Pillow đã có; khi thiếu, thông báo phụ thuộc trong `requirements.txt` và xử lý theo quyền môi trường. Không tự ý cài gói nếu môi trường không cho phép.
3. Để đầu vào và đầu ra ngoài thư mục skill. Luôn truyền `--input` và `--output` bằng đường dẫn tuyệt đối do user cung cấp hoặc đã xác định rõ; khi dùng một PDF nhiều trang, truyền thêm `--source-pdf` bằng đường dẫn tuyệt đối. Không dùng mặc định `./in` hay `./out`: engine giải quyết đường dẫn tương đối theo thư mục `scripts/`, có thể tạo dữ liệu trong skill. Không dùng `--force`.
4. Ưu tiên `--standalone`, cung cấp `--sheet`, `--grid`, `--page`, `--front`, gap, bleed, dấu cắt và mặt cần chạy. Tự sinh back chỉ khi user yêu cầu: `--auto-back left-right --back-rotation keep` hoặc `rotate180` theo yêu cầu. Đọc tham số CLI trước khi tạo lệnh; không thực hiện quy tắc khác chỉ vì thấy một trang trong reference.
5. Kiểm tra lưới trước, và nếu phù hợp chạy `--dry-run --json-output` với chính tham số đó. Dry-run không kiểm tra nội dung, kích thước hay số trang thực tế của PDF; không kết luận PDF đã hợp lệ từ dry-run. Chỉ tạo PDF khi công việc đã được user yêu cầu và quyền môi trường cho phép. Nếu user chỉ yêu cầu tạo lệnh hoặc preview, không tự chạy tạo PDF.
6. Kiểm tra `status`, mã thoát, `errors`, `warnings`, `files_created`, số trang từng mặt và `verify_md5`. Một mặt có thể đã được tạo khi mặt còn lại thất bại: báo `INCOMPLETE_OUTPUT` và liệt kê từng mặt, không coi đó là bộ hoàn chỉnh. `verify_md5.status=passed` với `files_checked=0` không chứng minh file nguồn đã được kiểm tra. Báo ngay nếu kiểm tra MD5 thất bại.

## Quy tắc cốt lõi

- Số trang từ 1; với nhiều file đơn lẻ chỉ dùng `1.pdf`, `2.pdf`, …; với `--source-pdf` số trong sơ đồ là số trang bên trong PDF.
- `null` là ô trống. Khi user yêu cầu tự sinh back N+1 theo trái–phải, giữ hàng và đảo thứ tự cột; ô `null` tương ứng vẫn trống. Tất cả ô đều `null` hiện không xuất PDF và báo lỗi.
- `1*` là xoay 180°. Với `--back-rotation keep`, trang back giữ góc front; `rotate180` cộng thêm 180° modulo 360. `--sheet-rotation` xoay toàn tờ và sơ đồ riêng với xoay từng ô.
- Không tự bật `--accept-layout-warnings`; chỉ sử dụng khi user chấp nhận cảnh báo. Nếu lưới hoặc vùng trang thực tế cộng bleed vượt tờ, không tìm cách bỏ qua.

## Báo kết quả

Nêu cấu hình chính và sơ đồ các mặt, trạng thái đầy đủ hay chưa đầy đủ, file đã tạo, lỗi/cảnh báo và kết quả MD5 kèm số file đã kiểm tra. Phân biệt kiểm tra sơ bộ, kết quả chạy PDF và xác nhận trực quan của user; không nhận định đã sẵn sàng in nếu chưa được kiểm tra phù hợp.
