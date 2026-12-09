"""Sinh mặt sau theo quy tắc bất quy tắc hoặc cặp trang 2-up."""

from .common import compute_margin, normalize_gaps, parse_page_spec


def generate_back(front, mirror, rotation):
    if mirror not in ('left-right', 'top-bottom', 'pair-2up'):
        raise ValueError('Chọn left-right, top-bottom hoặc pair-2up')
    if rotation not in ('keep', 'rotate180'):
        raise ValueError('Chọn hướng mặt sau: keep hoặc rotate180')
    if not isinstance(front, list) or not front or not all(isinstance(row, list) for row in front):
        raise ValueError('Front phải là ma trận không rỗng')
    if not front[0] or any(len(row) != len(front[0]) for row in front):
        raise ValueError('Các hàng front phải có cùng số ô')
    if mirror == 'pair-2up' and (len(front) != 1 or len(front[0]) != 2):
        raise ValueError('pair-2up chỉ hỗ trợ 1 hàng × 2 cột')
    output = []
    for row in front:
        next_row = []
        for column, spec in enumerate(row):
            if spec is None:
                next_row.append(None)
                continue
            if spec == '' or spec == 0 or isinstance(spec, bool):
                raise ValueError('Ô trống phải là null, số trang phải dương')
            number, angle = parse_page_spec(spec)
            if number is None or number < 1:
                raise ValueError('Số trang phải dương')
            angle = (angle + (180 if rotation == 'rotate180' else 0)) % 360
            number += -1 if mirror == 'pair-2up' and column == 0 else 1
            if number < 1:
                raise ValueError('Trang sinh ra nhỏ hơn 1; cần người dùng quyết định trang trống')
            next_row.append(f'{number}@{angle}' if angle else number)
        output.append(next_row[::-1] if mirror in ('left-right', 'pair-2up') else next_row)
    return output[::-1] if mirror == 'top-bottom' else output


def apply_auto_back(cfg, batches_filter, mirror_arg, rotation_arg):
    settings = cfg.get('auto_back')
    if settings is not None and not isinstance(settings, dict):
        raise ValueError('auto_back phải là object')
    if settings is None and mirror_arg is None and rotation_arg is None:
        return cfg
    settings = settings or {}
    mirror = mirror_arg if mirror_arg is not None else settings.get('mirror')
    rotation = rotation_arg if rotation_arg is not None else settings.get('rotation')
    if mirror not in ('left-right', 'top-bottom', 'pair-2up') or rotation not in ('keep', 'rotate180'):
        raise ValueError('Cần chọn đối xứng và hướng trang mặt sau')
    grid, sheet, page = cfg['grid'], cfg['sheet_mm'], cfg['page_mm']
    cols, rows = grid['cols'], grid['rows']
    if mirror == 'pair-2up' and (cols != 2 or rows != 1):
        raise ValueError('pair-2up chỉ hỗ trợ 1 hàng × 2 cột')
    gx = normalize_gaps(grid.get('gap_x_mm', 0), cols - 1, 'gap_x_mm')
    gy = normalize_gaps(grid.get('gap_y_mm', 0), rows - 1, 'gap_y_mm')
    gw, gh = cols * page['w'] + sum(gx), rows * page['h'] + sum(gy)
    mx, my = compute_margin(sheet['w'], sheet['h'], gw, gh, cfg.get('sheet_anchor', 'center'))
    horizontal = mirror in ('left-right', 'pair-2up')
    gaps = gx if horizontal else gy
    margin = mx if horizontal else my
    remaining = sheet['w'] - gw - mx if horizontal else sheet['h'] - gh - my
    if abs(margin - remaining) > 1e-9 or any(abs(a-b) > 1e-9 for a, b in zip(gaps, reversed(gaps))):
        raise ValueError('Lưới không đối xứng theo chiều lật; cần điều chỉnh điểm neo hoặc gap')
    sides = cfg.get('sides', [])
    sides = [sides] if isinstance(sides, dict) else sides
    if not isinstance(sides, list) or not sides:
        raise ValueError('sides phải là danh sách batch không rỗng')
    selected = [i for i in range(len(sides)) if not batches_filter or i + 1 in batches_filter]
    if not selected or (batches_filter and any(n < 1 or n > len(sides) for n in batches_filter)):
        raise ValueError('Batch được chọn không tồn tại')
    for i in selected:
        batch = sides[i]
        if not isinstance(batch, dict) or 'front' not in batch:
            raise ValueError(f'Batch {i+1} thiếu front')
        if 'back' in batch:
            raise ValueError(f'Batch {i+1} đã có back; không tự ghi đè')
        front = batch['front']
        if not isinstance(front, list) or len(front) != rows or any(not isinstance(row, list) or len(row) != cols for row in front):
            raise ValueError(f'Batch {i+1} front phải có {rows} hàng × {cols} cột')
        batch['back'] = generate_back(front, mirror, rotation)
    cfg['sides'] = sides
    cfg['auto_back'] = {'mirror': mirror, 'rotation': rotation}
    return cfg
