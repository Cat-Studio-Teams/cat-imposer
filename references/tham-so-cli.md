# Tham số CLI của engine trong gói

Điểm chạy: `scripts/impose.py` tính từ thư mục skill. Không phụ thuộc thư mục làm việc hiện tại: dùng đường dẫn tuyệt đối tới script, input, output và PDF. Bắt buộc chỉ rõ `--input` và `--output` nằm ngoài thư mục skill; nếu bỏ qua, `./in` và `./out` mặc định được tính từ thư mục `scripts/`.

## Chế độ độc lập

`--standalone` không đọc JSON. Bắt buộc `--sheet WxH`, `--grid COLSxROWS`, `--page WxH`, `--front MATRIX`. Các kích thước và gap theo mm; grid là cột ngang × hàng dọc. Dùng `--gap-x`, `--gap-y` cho khoảng cách; một số cho mọi khe hoặc danh sách số cách nhau bằng dấu phẩy. `--bleed MM` hoặc `--no-bleed`; `--trim` bật hoặc `--no-trim` tắt dấu cắt.

Đường dẫn: `--input DIR`, `--output DIR`, và tùy chọn `--source-pdf FILE`. Khi dùng một PDF nhiều trang, số trong sơ đồ là số trang của file; khi không dùng, số N là trang đầu file `N.pdf` trong input.

Sơ đồ: `--front` / `-F`, `--back` / `-B`; các ô cách nhau bằng dấu phẩy, hàng bằng `;`, ví dụ `"1,3;5,7"`. Ô trống là `null`; xoay bằng `1*`, `1@90`, `1@-90`, `1@180`, `1@270`, `1@-270`. Mặc định chạy cả hai mặt có trong cấu hình; `--side front`, `back`, `both` lựa chọn mặt.

Back tự sinh: `--auto-back left-right` hoặc `top-bottom` và bắt buộc `--back-rotation keep` hoặc `rotate180`. `pair-2up` là chế độ riêng theo quy tắc cặp trang, không dùng thay cho N+1. Không dùng back tự sinh nếu đã có back thủ công. `--sheet-rotation` xoay toàn bộ tờ; các giá trị hỗ trợ ±90, ±180, ±270.

`--dry-run` chỉ kiểm tra sơ bộ; `--json-output` để đọc kết quả cấu trúc. `--accept-layout-warnings` chỉ dùng khi user đã chấp nhận cảnh báo kích thước; không bỏ qua trường hợp vượt tờ. `--no-verify` tắt MD5, không tự sử dụng. `--force` không khả dụng.

Ví dụ PowerShell; thay tất cả đường dẫn bằng giá trị thực tế ngoài thư mục skill:

```powershell
python -B "<skill>\scripts\impose.py" --standalone --input "C:\jobs\in" --source-pdf "C:\jobs\catalog.pdf" --output "C:\jobs\out" --sheet 860x650 --grid 4x2 --page 210x297 --gap-x 4 --gap-y 10 --bleed 2 --trim --front "1,3,5,7;9,11,13,15" --auto-back left-right --back-rotation keep --dry-run --json-output
```

Bỏ `--dry-run` khi user đã yêu cầu tạo PDF và đã kiểm tra sơ bộ. Không chèn lệnh shell bằng cách nối nội dung do user cung cấp mà không dùng cơ chế trích dẫn phù hợp.

## Lưu ý bản sao hướng dẫn

`huong-dan-ai.md` và `work-ai.md` là bản sao nguyên văn hướng dẫn tại dự án gốc. Những đường dẫn `imposer.py`, lệnh mẫu, hướng dẫn về JSON/UI hoặc thư mục tương đối trong đó có thể chỉ phù hợp dự án gốc. Với gói này, sử dụng `scripts/impose.py`, chế độ `--standalone` và đường dẫn tuyệt đối như trên. Giao diện trong `assets/tao-lenh.html` chỉ tạo lệnh PowerShell, không tự chạy lệnh.
