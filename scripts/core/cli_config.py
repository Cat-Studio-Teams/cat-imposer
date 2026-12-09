"""Cấu hình CLI độc lập và các giá trị ghi đè, không sửa file JSON."""

import math
import re
from .cli import parse_page_size


def prepare_config(args, cfg):
    if args.trim and args.no_trim:
        raise ValueError('--trim và --no-trim loại trừ nhau')
    if args.standalone:
        if not all((args.sheet, args.grid, args.page, args.front)):
            raise ValueError('--standalone cần --sheet, --grid, --page và --front')
        cfg = {'input_dir': './in', 'output_dir': './out',
               'sheet_anchor': 'center', 'bleed_mm': 0, 'bleed_dpi': 300,
               'trim_mark': {'enabled': False, 'line_width_mm': 0.3,
                             'length_mm': 3, 'offset_mm': 0},
               'verify_md5': True, 'sides': [{}]}
    if args.sheet is not None:
        cfg['sheet_mm'] = parse_page_size(args.sheet)
    if args.page is not None:
        cfg['page_mm'] = parse_page_size(args.page)
    if args.grid is not None:
        m = re.fullmatch(r'\s*(\d+)\s*[xX]\s*(\d+)\s*', args.grid)
        if not m or int(m[1]) < 1 or int(m[2]) < 1:
            raise ValueError('--grid cần số cột và hàng dương, ví dụ 4x2')
        cfg.setdefault('grid', {}).update(cols=int(m[1]), rows=int(m[2]))
    for option, key in ((args.gap_x, 'gap_x_mm'), (args.gap_y, 'gap_y_mm')):
        if option is not None:
            try:
                gaps = [float(v.strip()) for v in option.split(',')]
            except ValueError:
                raise ValueError(f'{key} phải gồm các số không âm')
            if not gaps or any(not math.isfinite(v) or v < 0 for v in gaps):
                raise ValueError(f'{key} phải gồm các số không âm hữu hạn')
            cfg.setdefault('grid', {})[key] = gaps[0] if len(gaps) == 1 else gaps
    if args.trim:
        cfg.setdefault('trim_mark', {})['enabled'] = True
    return cfg
