# huong-dan-ai.md — Chạy imposer.py

## 🚫 KHÔNG ĐỌC
Không đọc `imposer.py`, `Backup/`, `.git/`.
Khi vận hành, chỉ đọc: file này, `work-ai.md`, `imposition.json`, output của `--help` và `--json-output`. Chương trình được đọc PDF để bình bản và kiểm tra MD5; không sửa PDF nguồn.

## ⚡ LỆNH CHẠY MẪU

Điều chỉnh tham số theo yêu cầu của user và cấu hình thực tế. Các lệnh dưới đây
là ví dụ, không phải lệnh bắt buộc giữ nguyên cho mọi công việc.

    python imposer.py --dry-run --json-output
    python imposer.py --batch 1 --side front --json-output
    python imposer.py --json-output
    python imposer.py --quiet

## 📋 WORKFLOW BẮT BUỘC

Dùng cùng nguồn PDF, batch, sơ đồ và các tham số cần thiết trong các bước.
Ví dụ chọn một PDF nhiều trang và tự sinh back khi grid trong JSON là 4×2:

    python imposer.py --source-pdf "catalog.pdf" --front "1,3,5,7;9,11,13,15" --auto-back left-right --back-rotation keep --dry-run --json-output

Số trong sơ đồ là số trang trong PDF đã chọn. Back sinh theo N+1, đối xứng
trái–phải trong cùng hàng; chỉ bật tự sinh khi user yêu cầu. `keep` giữ góc
front, `rotate180` cộng thêm 180° vào góc tương ứng ở back. Xem `work-ai.md`
để biết điều kiện áp dụng, ví dụ và giới hạn của dry-run.

Có thể dùng `--standalone` với `--sheet`, `--grid`, `--page`, `--front`, nguồn
PDF, `--gap-x` và `--gap-y` để chạy không cần JSON. `tao-lenh.html` tạo lệnh
PowerShell cho chế độ này. Trong chế độ JSON cũ, các tham số tương ứng ghi đè
trong bộ nhớ; không tự sửa JSON theo quy tắc bên dưới. Xem `work-ai.md`.

**Bước 1 — Preview:**
Chạy lệnh của công việc với `--dry-run --json-output`.
- `status == "dry-run"` → cấu hình và sự hiện diện file qua kiểm tra sơ bộ; dry-run chưa kiểm tra số trang hoặc kích thước thực tế trong PDF. Sang Bước 2.
- `status == "error"` → báo `errors[0].code` + `errors[0].message`, DỪNG.

**Bước 2 — Test 1 batch:**
Chạy cùng cấu hình, bỏ `--dry-run` và chọn một batch cùng mặt cần kiểm tra;
ví dụ dùng `--batch 1 --side front --json-output` nếu batch 1 là batch cần test.
- `status == "success"` → sang Bước 3.
- `verify_md5.status == "failed"` → CẢNH BÁO USER NGAY, DỪNG.
- `status == "error"` → báo `errors` và `warnings`, DỪNG. Xem `files_created`: có thể một mặt đã được tạo nhưng kết quả vẫn chưa hoàn chỉnh.

**Bước 3 — Production:**
Chạy cùng cấu hình với các batch và mặt user yêu cầu, kèm `--json-output`.
Báo cáo `status`, `exit_code`, `errors`, `warnings`, `files_created`,
`summary.total_files`, `summary.total_pages`, `summary.total_mismatch`,
`verify_md5.status` và `verify_md5.files_checked`. Chỉ báo nguồn đã được kiểm
tra MD5 nếu số file đã kiểm tra lớn hơn 0; không coi một mặt đã tạo là đủ bộ.

## 🛑 DỪNG NGAY VÀ BÁO USER KHI

- Exit code 1 → thiếu `imposition.json`, báo user tạo.
- Exit code 2 → cấu hình không hợp lệ, có thể gồm lưới vượt khổ; báo mã, nội dung và vị trí lỗi.
- Exit code 3 → rotation sai, báo sửa thành `@90/@180/@270`.
- Exit code 5 → **file gốc bị thay đổi**, liệt kê `verify_md5.files_changed`.
- Exit code 4 → không tạo được đầu ra hoặc đầu ra chưa hoàn chỉnh; kiểm tra cả `errors`, `warnings` và `files_created`.
- Bất kỳ `status == "error"` → báo lỗi và các file đã tạo nếu có, KHÔNG tự sửa JSON.

## 🚫 KHÔNG LÀM

- Không đọc `imposer.py`.
- Không tự sửa `imposition.json`.
- Không dùng `--force`: chương trình đã chặn ghi đè PDF.
- Không chạy full khi chưa test `--batch 1`.
- Không viết script Python mới — chỉ chạy lệnh shell.

## 📖 TRA CỨU (chỉ khi user hỏi)

- `null` (trang trống) → `work-ai.md` mục "Trang trống".
- `gap_x_mm`/`gap_y_mm` dạng array (gáy, catalog) → `work-ai.md` mục "Gap per-khe".
- Rotation `@90/@180/@270` → `work-ai.md` mục "Rotation".
- Exit codes đầy đủ → `work-ai.md` mục "Exit codes".
