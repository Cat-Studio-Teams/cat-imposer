"""Xoay đồng thời tờ in, lưới và nội dung các ô."""

from .common import normalize_gaps, parse_page_spec


def rotate_sheet(cfg, degrees):
    """Xoay cả cấu hình theo chiều kim đồng hồ, không tự sửa JSON nguồn."""
    if degrees not in (-270, -180, -90, 90, 180, 270):
        raise ValueError('Góc xoay tờ phải là ±90, ±180 hoặc ±270')
    for _ in range((degrees % 360) // 90):
        grid = cfg['grid']
        cols, rows = grid['cols'], grid['rows']
        gap_x = normalize_gaps(grid.get('gap_x_mm', 0), cols - 1, 'gap_x_mm')
        gap_y = normalize_gaps(grid.get('gap_y_mm', 0), rows - 1, 'gap_y_mm')
        sides = cfg.get('sides', [])
        sides = [sides] if isinstance(sides, dict) else sides
        if not isinstance(sides, list) or not sides:
            raise ValueError('sides phải là danh sách batch không rỗng')
        for batch in sides:
            if not isinstance(batch, dict):
                raise ValueError('Mỗi batch phải là object')
            for side in ('front', 'back'):
                if side not in batch:
                    continue
                matrix = batch[side]
                if (not isinstance(matrix, list) or len(matrix) != rows or
                        any(not isinstance(row, list) or len(row) != cols for row in matrix)):
                    raise ValueError(f'{side}: ma trận phải có {rows} hàng × {cols} cột')
                rotated = []
                for row in zip(*matrix[::-1]):
                    new_row = []
                    for spec in row:
                        if spec is None or spec == '' or spec == 0:
                            new_row.append(spec)
                            continue
                        number, angle = parse_page_spec(spec)
                        angle = (angle + 90) % 360
                        new_row.append(f'{number}@{angle}' if angle else number)
                    rotated.append(new_row)
                batch[side] = rotated
        cfg['sides'] = sides
        grid.update(cols=rows, rows=cols, gap_x_mm=gap_y[::-1], gap_y_mm=gap_x)
        for key in ('sheet_mm', 'page_mm'):
            cfg[key]['w'], cfg[key]['h'] = cfg[key]['h'], cfg[key]['w']
        anchor = cfg.get('sheet_anchor', 'center')
        anchors = {'top_left': 'top_right', 'top_right': 'bottom_right',
                   'bottom_right': 'bottom_left', 'bottom_left': 'top_left', 'center': 'center'}
        if anchor not in anchors:
            raise ValueError(f'sheet_anchor không hợp lệ: {anchor}')
        cfg['sheet_anchor'] = anchors[anchor]
    return cfg
