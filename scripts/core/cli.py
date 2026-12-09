"""Tham số dòng lệnh của imposer."""

import argparse
import math
import sys

from .common import VERSION, EXIT_BAD_ARGS, parse_page_spec

def parse_page_size(value):
    try:
        parts = value.lower().split('x')
        if len(parts) != 2:
            raise ValueError
        width, height = (float(v) for v in parts)
        if not all(math.isfinite(v) and v > 0 for v in (width, height)):
            raise ValueError
        return {'w': width, 'h': height}
    except ValueError:
        raise ValueError('Kích thước trang phải có dạng 210x297 mm')

def parse_matrix(value):
    matrix = []
    for row in value.split(';'):
        cells = []
        for cell in row.split(','):
            cell = cell.strip()
            if not cell:
                raise ValueError('Ô trống phải ghi null')
            spec = None if cell.lower() == 'null' else cell
            parse_page_spec(spec)
            cells.append(spec)
        matrix.append(cells)
    return matrix

AI_REFERENCE = """
================================================================
AI AGENT QUICK REFERENCE
================================================================

Recommended workflows:
  Safe test       : python imposer.py --batch 1 --side front --dry-run
  Preview all     : python imposer.py --dry-run
  Production      : python imposer.py --quiet
  Structured out  : python imposer.py --json-output
  Override bleed  : python imposer.py --bleed 5 -o ./out_test

Requirements:
  - imposition.json is required unless --standalone is specified
  - Source PDFs (1.pdf, 2.pdf, ...) in input_dir, or use --source-pdf FILE
  - File gốc KHÔNG BAO GIỜ bị sửa (read-only, verify MD5)
  - Bleed engine TÍCH HỢP sẵn — không cần file bleed.py riêng

Exit codes:
  0 = Success
  1 = Missing imposition.json
  2 = Invalid JSON syntax
  3 = Rotation parse error (check @90/@-90/@180/@270/@-270)
  4 = All cells failed (không place được trang nào)
  5 = MD5 verify failed (source file bị thay đổi!)
  6 = Invalid CLI arguments
  7 = Trim mark config error

JSON output schema (--json-output):
  {
    "status": "success" | "error" | "dry-run",
    "exit_code": int,
    "version": "6.1",
    "config": {sheet_mm, grid, page_mm, bleed_mm, trap_mm, ...},
    "files_created": [{name, path, size_mb, pages_placed,
                       mismatch_count, side, batch}],
    "summary": {batches_processed, total_files, total_pages, total_mismatch},
    "verify_md5": {status, files_checked, files_changed},
    "warnings": [...],
    "errors": [{code, message, location}]
  }
================================================================
"""


class ExitCodeParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write(f'{self.prog}: error: {message}\n')
        sys.exit(EXIT_BAD_ARGS)

def build_parser():
    p = ExitCodeParser(
        prog='imposer.py',
        description='Impose PDF theo imposition.json (các module trong core)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=AI_REFERENCE,
    )
    p.add_argument('-i', '--input', metavar='DIR',
                   help='Override input_dir từ JSON')
    p.add_argument('--source-pdf', metavar='FILE',
                   help='Một PDF nhiều trang; số trong sơ đồ là số trang của file')
    p.add_argument('-o', '--output', metavar='DIR',
                   help='Override output_dir từ JSON')
    p.add_argument('--standalone', action='store_true', help='Chạy độc lập, không đọc imposition.json')
    p.add_argument('--sheet', metavar='WxH', help='Khổ tờ in theo mm, ví dụ 860x650')
    p.add_argument('--grid', metavar='COLSxROWS', help='Số cột x số hàng, ví dụ 4x2')
    p.add_argument('--gap-x', metavar='MM', help='Gap ngang: một số hoặc danh sách phân cách bằng dấu phẩy')
    p.add_argument('--gap-y', metavar='MM', help='Gap dọc: một số hoặc danh sách phân cách bằng dấu phẩy')
    p.add_argument('--trim', action='store_true', help='Bật dấu cắt')
    p.add_argument('--batch', metavar='LIST',
                   help='Chỉ chạy batch: 1 | 1,3,5 | 1-5 | 1-3,5')
    p.add_argument('--side', choices=['front', 'back', 'both'],
                   default='both', help='Mặt cần chạy (default: both)')
    p.add_argument('-F', '--front', metavar='MATRIX',
                   help='Sơ đồ mặt trước, ví dụ "4*,1*;2,3"')
    p.add_argument('-B', '--back', metavar='MATRIX',
                   help='Sơ đồ mặt sau; dùng ; để phân cách hàng')
    p.add_argument('--auto-back', choices=['left-right', 'top-bottom', 'pair-2up'],
                   help='Sinh back: N+1 đối xứng hoặc quy tắc cặp trang pair-2up')
    p.add_argument('--back-rotation', choices=['keep', 'rotate180'],
                   help='Hướng trang back: giữ nguyên hoặc cộng 180 độ')
    p.add_argument('-P', '--page', metavar='WxH',
                   help='Kích thước trang theo mm, ví dụ 210x297')
    p.add_argument('--sheet-rotation', type=int, metavar='DEG',
                   help='Xoay toàn bộ tờ và sơ đồ: ±90, ±180 hoặc ±270 độ')
    p.add_argument('--dry-run', action='store_true',
                   help='Preview kế hoạch, KHÔNG tạo file output')
    p.add_argument('--bleed', metavar='MM', type=float,
                   help='Override bleed_mm (vd: --bleed 5)')
    p.add_argument('--no-bleed', action='store_true',
                   help='Tắt bleed (bleed_mm = 0)')
    p.add_argument('--no-trim', action='store_true',
                   help='Tắt trim mark')
    p.add_argument('--no-verify', action='store_true',
                   help='Tắt verify MD5 (chạy nhanh hơn)')
    p.add_argument('--accept-layout-warnings', action='store_true',
                   help='Chấp nhận cảnh báo lệch kích thước khi vẫn nằm trong khổ giấy')
    p.add_argument('--force', action='store_true',
                   help='Không khả dụng: ghi đè PDF bị cấm')
    p.add_argument('--json-output', action='store_true',
                   help='Output kết quả dạng JSON (cho AI Agent)')
    p.add_argument('-v', '--verbose', action='store_true',
                   help='Log chi tiết')
    p.add_argument('-q', '--quiet', action='store_true',
                   help='Chỉ in lỗi + tổng kết')
    p.add_argument('--version', action='version',
                   version=f'imposer.py v{VERSION}')
    return p

def parse_batch_list(s):
    result = []
    for part in s.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            try:
                a, b = part.split('-', 1)
                a, b = int(a), int(b)
                if a > b:
                    raise ValueError
            except ValueError:
                raise argparse.ArgumentTypeError(
                    f'Batch range không hợp lệ: "{part}"'
                )
            result.extend(range(a, b + 1))
        else:
            try:
                result.append(int(part))
            except ValueError:
                raise argparse.ArgumentTypeError(
                    f'Batch không hợp lệ: "{part}"'
                )
    return sorted(set(result))
