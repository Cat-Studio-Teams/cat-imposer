# work-ai.md — Reference cho imposer.py v6.1

## Tool làm gì
Place nhiều PDF nhỏ vào lưới trên tờ in lớn. Tự động bleed, trim mark, xoay.
File gốc read-only, verify MD5.

`imposer.py` là điểm khởi chạy; mã xử lý nằm trong `core/`. Không sửa `bleed.py`.

## Lệnh & tham số

Giao diện `tao-lenh.html` (mở cùng thư mục với `tao-lenh.js`) tạo lệnh
PowerShell cho chế độ `--standalone`. Chế độ này không đọc hay yêu cầu
`imposition.json`; cần `--sheet`, `--grid`, `--page`, `--front`, và nguồn PDF.
Ví dụ `--sheet 860x650 --grid 4x2 --page 210x297 --gap-x 4 --gap-y 10`;
`--trim` bật dấu cắt, `--no-trim` tắt. `--gap-x`/`--gap-y` cũng nhận danh sách
số phân cách bằng dấu phẩy. Các tham số này có thể dùng để ghi đè trong bộ nhớ
ở chế độ JSON cũ. Chương trình vẫn không sửa file JSON.
Mở PowerShell tại thư mục dự án; đường dẫn PDF tương đối được tính từ thư mục
input (mặc định `./in`), đường dẫn output tương đối tính từ thư mục dự án.

    python imposer.py                          # chạy full
    python imposer.py --dry-run                # preview, không tạo file
    python imposer.py --batch 1 --side front   # test 1 batch
    python imposer.py --json-output            # output JSON cho AI
    python imposer.py --quiet                  # chỉ lỗi + tổng kết
    python imposer.py --help                   # xem AI AGENT QUICK REFERENCE

Override: `--bleed MM`, `--no-bleed`, `--no-trim`, `--no-verify`,
`-i DIR`, `-o DIR`, `--batch 1,3,5` hoặc `1-5`.

`--force` bị chặn để không ghi đè PDF. `--dry-run` kiểm tra cấu hình và sự hiện diện của file, không xác nhận nội dung PDF có xử lý được. Nếu PDF thiếu hoặc không xử lý được, chương trình báo lỗi và không lưu mặt bình bản đó.

Khi chạy bình bản, chương trình so sánh CropBox sau xoay với `page_mm`, dung sai 0,01 mm. Nếu lệch nhưng vẫn nằm trong tờ in, có thể xác nhận bằng `--accept-layout-warnings`. Nếu lưới hoặc kích thước thực tế cộng bleed vượt tờ in, chương trình dừng, kể cả khi dùng tùy chọn xác nhận. `--dry-run` không kiểm tra kích thước PDF thực tế.

Việc kiểm tra lưới diễn ra trước khi đọc kích thước trang PDF thực tế. Một mặt
có thể đã tạo trước khi mặt khác bị lỗi; khi đó kết quả chung là `error` /
`INCOMPLETE_OUTPUT` và vẫn có file trong `files_created`. Báo rõ mặt thành công,
mặt thất bại và `warnings`; không coi đó là bộ hai mặt hoàn chỉnh.

Nhập nhanh trên một dòng, dùng cấu hình lưới và giấy trong JSON:

    python imposer.py --page 210x297 --front "4*,1*;2,3" --side front --json-output

`--front` (`-F`) và `--back` (`-B`) phân cách ô bằng dấu phẩy, hàng bằng dấu chấm phẩy; ô trống dùng `null`. `--page` (`-P`) ghi rộng × cao theo mm. Giá trị nhập thay phần tương ứng trong bộ nhớ, không sửa JSON; mặt không nhập vẫn lấy từ JSON. Với nhiều batch phải chọn một batch bằng `--batch`.

## PDF nhiều trang

Với chế độ nhiều PDF đơn lẻ, quy định tên file là `1.pdf`, `2.pdf`, …
`xxx.pdf`, trong đó `xxx` là số trang nguyên dương; tên file không có khoảng
trắng. Trong sơ đồ chỉ ghi số tương ứng, ví dụ `1,2,3,4`. Không dùng các tên
như `page-3.pdf` hay ghi `page-3` trong sơ đồ. User và AI Agent chuẩn bị tên
file theo quy ước này trước khi chạy; không tự đổi tên file nguồn.

Mặc định, số `3` trong sơ đồ lấy trang đầu của `3.pdf` trong `input_dir`. Để chọn một PDF nhiều trang, dùng `--source-pdf "catalog.pdf"` hoặc khai báo `"source_pdf": "catalog.pdf"` trong JSON. Đường dẫn tương đối tính từ `input_dir`; có thể dùng đường dẫn tuyệt đối. Khi đó số `3` là trang thứ 3 của file đã chọn; vẫn dùng `3*`, `3@90`... để xoay. Không tách hoặc sửa PDF nguồn. Chương trình kiểm tra trang tồn tại khi chạy, và MD5 kiểm tra file nguồn một lần. Dry-run chỉ kiểm tra file tồn tại, chưa kiểm tra số trang trong PDF.

## Tự sinh mặt sau bất quy tắc

Quy tắc đã xác nhận cho lật trái–phải: mỗi ô front N tương ứng với N+1
ở cùng hàng, cột đối xứng trên back. Ví dụ:

    4 cột × 2 hàng: front 1,3,5,7;9,11,13,15 → back 8,6,4,2;16,14,12,10
    2 cột × 2 hàng: front 1,3;5,7             → back 4,2;8,6

Ví dụ CLI với grid 4 cột × 2 hàng đã đặt trong JSON:

    python imposer.py --front "1,3,5,7;9,11,13,15" --auto-back left-right --back-rotation keep --json-output

Chỉ dùng tự sinh khi có yêu cầu; cách khai báo `back` thủ công vẫn giữ nguyên.
Với ô có xoay, chọn `keep` hoặc `rotate180` theo hướng mặt sau thực tế.
Ví dụ front `1*` sinh `2@180` với `keep`; với `rotate180`, góc back cộng
thêm 180° nên sinh trang `2` ở góc 0°. Trang back được đặt tại ô đối xứng.

Chọn `--auto-back left-right` để đảo cột trái-phải, hoặc `--auto-back top-bottom` để đảo hàng trên-dưới; đồng thời phải chọn `--back-rotation keep` (giữ góc front) hoặc `--back-rotation rotate180` (cộng 180°). Mỗi trang được thay bằng N+1; ví dụ front `1,3,5,7` với left-right và keep cho back `8,6,4,2`. Ô `null` do người dùng khai báo được giữ trống. Sơ đồ sinh ra nằm trong `config.sides` của JSON output.

Có thể cấu hình `"auto_back": {"mirror": "left-right", "rotation": "keep"}` trong JSON. Chức năng không ghi đè `back` đã khai báo; báo lỗi khi thiếu front, chọn batch không tồn tại, hoặc lưới không đối xứng về vị trí theo chiều lật do gap hay điểm neo. Phải kiểm tra sơ đồ, chiều lật và hướng trang trước khi in; quy tắc này không tự suy ra kiểu đóng sách.

`--auto-back pair-2up` dùng quy tắc của `test.html` cho lưới 1 hàng × 2 cột: back trái = front phải + 1; back phải = front trái − 1. Ví dụ front `8,1` → back `2,7`. Phải chọn `--back-rotation keep` hoặc `rotate180`; nếu sinh số trang nhỏ hơn 1 thì báo lỗi, không tự thêm trang trắng. Chế độ này chỉ sinh mặt sau, không tự lập toàn bộ tay sách hoặc bù trang thiếu.

`--sheet-rotation 90` xoay cả tờ, lưới và hướng từng trang 90° thuận chiều kim đồng hồ; có thể dùng `-90`, `180`, `-180`, `270`, `-270`. Chương trình đổi chiều khổ giấy, khổ ô, vị trí ô, khoảng cách và điểm neo tương ứng; không tự áp dụng xoay khi không có tham số. Sơ đồ đã biến đổi được trả trong `config.sides` khi dùng `--json-output`.

## Rotation per-cell

Trong matrix JSON `front`/`back`:
- `1` → 0°
- `1@90` / `1@180` / `1@270` → xoay thuận chiều kim đồng hồ
- `1@-90` / `1@-180` / `1@-270` → xoay ngược chiều kim đồng hồ
- `1@-90` tương đương `1@270`; `1@-270` tương đương `1@90`.
- `1*` hoặc `1*180` → alias của `@180`
- `null` → trang trống (ô không có PDF)

Sai (gây exit code 3): `1@`, `1@45`, `1@0`.

## Trang trống — `null`

    "front": [[1, 2, 3, 4], [5, 6, 7, null]]
                                  ↑ R2C4 trống

Quy tắc:
- `null` là JSON null (không ngoặc kép, không phải `"null"`, không phải `0`).
- Đếm đủ `rows × cols` phần tử (null vẫn tính 1).
- Không tự thêm `null` khi user thiếu trang → hỏi user.
- File PDF trắng có thật (50.pdf rỗng) → ghi `50`, không dùng `null`.
- Nếu tất cả ô ở cả hai mặt đều `null`, sơ đồ back vẫn được sinh với các ô trống,
  nhưng chương trình không xuất PDF và báo `ALL_FAILED` (exit code 4). Số file
  MD5 đã kiểm tra có thể bằng 0; không báo đã kiểm tra nguồn nếu `files_checked` là 0.
- Nếu chỉ một số ô là `null`, các ô đó để trống; những ô có trang vẫn phải vượt
  qua các bước kiểm tra nguồn, kích thước và khổ giấy.

## Gap per-khe

`grid.cols` là số cột theo chiều ngang; `grid.rows` là số hàng theo chiều dọc. Ví dụ: 4×2 là `cols: 4, rows: 2`, khác với 2×4. Kích thước lưới là `cols × page.w + tổng gap_x` theo chiều ngang và `rows × page.h + tổng gap_y` theo chiều dọc. Chương trình báo lỗi nếu lưới hoặc bleed ngoài cùng không nằm trọn trên tờ in tại vị trí `sheet_anchor` đã chọn.

`gap_x_mm` cần `cols-1` giá trị. `gap_y_mm` cần `rows-1` giá trị.

- Số đơn → uniform: `"gap_x_mm": 4` (nhân bản thành `[4,4,4]`).
- Array → per-gap: `"gap_x_mm": [0, 4, 0]`.
- Gáy (nếp gấp) → gap = 0. Cắt → gap 3–5mm.
- Portrait → gáy ở `gap_x_mm`. Landscape → gáy ở `gap_y_mm`.
- Array sai length hoặc có số âm → exit code 2 (`INVALID_GAP`).
- `gap = 0` + `bleed_mm > 0` → tool cảnh báo bleed chồng tại gáy.

## Exit codes

| Code | Ý nghĩa | Hành động AI |
|------|---------|--------------|
| 0 | OK | Báo thành công |
| 1 | Thiếu imposition.json | Báo user tạo |
| 2 | JSON hoặc cấu hình không hợp lệ, gồm lưới vượt khổ | Báo mã, nội dung và vị trí trong `errors` |
| 3 | Rotation parse lỗi | Báo sửa `@90/@180/@270` |
| 4 | Không tạo được output hoặc output chưa hoàn chỉnh | Báo `errors`, `warnings` và các mặt trong `files_created` |
| 5 | MD5 fail (file gốc bị sửa) | **CẢNH BÁO NGAY** |
| 6 | CLI args lỗi | AI tự sửa lệnh |
| 7 | Trim mark config lỗi | Báo check JSON |

## JSON output (`--json-output`)

    {
      "status": "success" | "error" | "dry-run",
      "exit_code": 0,
      "summary": {
        "total_files": 2, "total_pages": 12, "total_mismatch": 0
      },
      "files_created": [
        {"name": "...", "path": "...", "pages_placed": 8, "side": "front"}
      ],
      "verify_md5": {"status": "passed", "files_changed": []},
      "warnings": [],
      "errors": [{"code": "...", "message": "...", "location": "..."}]
    }

## Anti-patterns

| ❌ Sai | ✅ Đúng |
|--------|---------|
| Sửa `imposition.json` mỗi lần test | Dùng CLI override |
| Bỏ qua `verify_md5.status == "failed"` | Báo user NGAY |
| Dùng `1@0` | Dùng `1` |
| Chạy full khi chưa test batch 1 | `--batch 1` trước |
| Đặt `trap_mm` trong JSON | Xóa — TRAP_MM cố định 0.5mm |
| Tự thêm `null` khi user thiếu trang | Hỏi user |

## Performance

- `bleed_mm = 0` → nhanh hơn ~30%.
- `bleed_dpi = 300` → chuẩn CTP.
- 128 trang, bleed 3mm, 300dpi → ~2–5 phút.
- 1 batch, 1 side → ~15–30 giây.
