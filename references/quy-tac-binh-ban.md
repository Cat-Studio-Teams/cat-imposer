# Quy tắc bình bản đã xác nhận

Đơn vị là mm. Số cột là chiều ngang; số hàng là chiều dọc. Với gap đồng đều: rộng lưới = cột × rộng trang + (cột − 1) × gap X; cao lưới = hàng × cao trang + (hàng − 1) × gap Y. Cần xét vị trí neo, bleed và kích thước thực tế PDF. Code kiểm tra lưới trước khi đọc kích thước PDF thực tế.

## Mặt sau N+1, đối xứng trái–phải

Mỗi trang front N có mặt sau N+1; đặt back tại cùng hàng, cột đối xứng. Ví dụ:

```text
4 cột × 2 hàng
Front                 Back
 1   3   5   7         8   6   4   2
 9  11  13  15        16  14  12  10

2 cột × 2 hàng
Front       Back
 1  3        4  2
 5  7        8  6
```

Chỉ áp dụng khi user yêu cầu. `null` giữ trống tại vị trí đối xứng; không thay `null` bằng số 0. `--back-rotation keep` giữ góc từng trang; `rotate180` cộng 180° vào góc từng trang. Nếu front là `1*`, back tương ứng là `2@180` với `keep` hoặc `2` với `rotate180`.

## Kiểm tra và kết quả

Trang PDF sau xoay cần khớp kích thước ô; code có dung sai 0,01 mm. Lệch kích thước khi vẫn nằm trong tờ có thể được user chấp nhận; vượt khổ tờ là lỗi không thể bỏ qua bằng `--accept-layout-warnings`. User cần kiểm tra trực quan sơ đồ và chiều lật trước khi in.

`ALL_FAILED` có thể xuất hiện khi không trang nào được đặt, kể cả khi tất cả ô là `null`. `INCOMPLETE_OUTPUT` có thể đi kèm một mặt PDF đã tạo và mặt kia thất bại; đọc `files_created` cùng `errors` và `warnings`. `--dry-run` không kiểm tra trang trong PDF hay kích thước thực tế. Một kết quả MD5 chỉ có ý nghĩa với file nguồn nếu `files_checked > 0`.
