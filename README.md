# cat-imposer

Skill bình bản PDF lên tờ in lớn cho AI agent, dùng engine Cat Imposer (Python + PyMuPDF + Pillow).

## Nội dung

- `SKILL.md` — hướng dẫn cho agent: phạm vi, quy trình, quy tắc bình bản, cách báo kết quả.
- `scripts/impose.py` — engine CLI; module trong `scripts/core/`.
- `assets/tao-lenh.html` + `assets/tao-lenh.js` — giao diện offline soạn lệnh PowerShell.
- `references/` — tham số CLI, quy tắc bình bản, hướng dẫn AI.

## Yêu cầu

- Python 3
- `pip install -r requirements.txt` (PyMuPDF, Pillow)

## Cài đặt

```bash
git clone https://github.com/Cat-Studio-Teams/cat-imposer.git
cp -r cat-imposer ~/.claude/skills/     # hoặc /opt/skills/
```

## Dùng nhanh

Đọc `SKILL.md` trước. Tạo lệnh bằng `assets/tao-lenh.html` (mở offline), rồi chạy `scripts/impose.py` với đầu vào/đầu ra đặt ngoài thư mục skill.

## Giấy phép

MIT — xem `LICENSE`.
