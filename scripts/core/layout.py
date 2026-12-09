"""Đặt trang, dấu cắt và tạo một mặt bình bản."""

import fitz

from .common import TRAP_MM, mm2pt, pt2mm, parse_page_spec, compute_margin, normalize_gaps
from .bleed_engine import generate_page_with_bleed

PAGE_SIZE_TOLERANCE_MM = 0.01


def place_pdf_into_cell(target_page, pdf_path, cell_rect,
                         rotation, bleed_mm, dpi, accept_layout_warnings=False, page_index=0):
    src_doc = fitz.open(str(pdf_path))
    bleed_doc = fitz.open()
    try:
        if src_doc.needs_pass:
            raise ValueError("PDF encrypted")
        if src_doc.is_repaired:
            raise ValueError("PDF bị lỗi cấu trúc; cần người dùng kiểm tra")
        if len(src_doc) == 0:
            raise ValueError("PDF không có trang")

        if page_index < 0 or page_index >= len(src_doc):
            raise ValueError(f"Trang {page_index + 1} không tồn tại trong PDF ({len(src_doc)} trang)")
        sp = src_doc[page_index]
        box = sp.cropbox if not sp.cropbox.is_empty else sp.rect
        raw_w, raw_h = box.width, box.height
        actual_w, actual_h = (raw_h, raw_w) if rotation in (90, 270) else (raw_w, raw_h)
        delta_w = pt2mm(actual_w - cell_rect.width)
        delta_h = pt2mm(actual_h - cell_rect.height)
        warnings = []
        if abs(delta_w) > PAGE_SIZE_TOLERANCE_MM or abs(delta_h) > PAGE_SIZE_TOLERANCE_MM:
            warnings.append(
                f"Kích thước sau xoay {pt2mm(actual_w):.3f}×{pt2mm(actual_h):.3f} mm "
                f"không khớp ô {pt2mm(cell_rect.width):.3f}×{pt2mm(cell_rect.height):.3f} mm "
                f"(lệch {delta_w:+.3f}×{delta_h:+.3f} mm; dung sai {PAGE_SIZE_TOLERANCE_MM:g} mm)"
            )

        b = mm2pt(bleed_mm)
        if rotation in (0, 180):
            place_w, place_h = raw_w + 2*b, raw_h + 2*b
        else:
            place_w, place_h = raw_h + 2*b, raw_w + 2*b

        place_rect = fitz.Rect(
            cell_rect.x0 - b,
            cell_rect.y0 - b,
            cell_rect.x0 - b + place_w,
            cell_rect.y0 - b + place_h,
        )
        sheet = target_page.rect
        if (place_rect.x0 < sheet.x0 - 1e-6 or place_rect.y0 < sheet.y0 - 1e-6 or
                place_rect.x1 > sheet.x1 + 1e-6 or place_rect.y1 > sheet.y1 + 1e-6):
            raise ValueError("Kích thước thực tế và bleed vượt khổ giấy; không thể tiếp tục")

        if warnings and not accept_layout_warnings:
            raise ValueError('; '.join(warnings) + '; xác nhận bằng --accept-layout-warnings')

        generate_page_with_bleed(
            src_doc, page_index, bleed_doc,
            bleed_mm=bleed_mm, trap_mm=TRAP_MM, dpi=dpi,
        )
        target_page.show_pdf_page(
            place_rect, bleed_doc, 0,
            keep_proportion=False,
            rotate=(-rotation) % 360,
        )
        return raw_w, raw_h, warnings
    finally:
        bleed_doc.close()
        src_doc.close()

def draw_trim_marks(page, cell_rect,
                     line_w_pt, length_pt, offset_user_pt, bleed_pt,
                     is_left_edge, is_right_edge, is_top_edge, is_bottom_edge,
                     sheet_rect):
    color = (1.0, 1.0, 1.0, 1.0)
    offset_pt = max(offset_user_pt, bleed_pt)

    x0, y0, x1, y1 = cell_rect.x0, cell_rect.y0, cell_rect.x1, cell_rect.y1

    def clip_pt(x, y):
        return (max(sheet_rect.x0, min(sheet_rect.x1, x)),
                max(sheet_rect.y0, min(sheet_rect.y1, y)))

    def draw(p_start, p_end):
        a = clip_pt(*p_start)
        b = clip_pt(*p_end)
        if abs(b[0]-a[0]) + abs(b[1]-a[1]) < 0.1:
            return
        page.draw_line(fitz.Point(*a), fitz.Point(*b),
                       color=color, width=line_w_pt)

    if is_left_edge:
        draw((x0 - offset_pt, y0), (x0 - offset_pt - length_pt, y0))
        draw((x0 - offset_pt, y1), (x0 - offset_pt - length_pt, y1))
    if is_right_edge:
        draw((x1 + offset_pt, y0), (x1 + offset_pt + length_pt, y0))
        draw((x1 + offset_pt, y1), (x1 + offset_pt + length_pt, y1))
    if is_top_edge:
        draw((x0, y0 - offset_pt), (x0, y0 - offset_pt - length_pt))
        draw((x1, y0 - offset_pt), (x1, y0 - offset_pt - length_pt))
    if is_bottom_edge:
        draw((x0, y1 + offset_pt), (x0, y1 + offset_pt + length_pt))
        draw((x1, y1 + offset_pt), (x1, y1 + offset_pt + length_pt))

def build_side(side_key, matrix, cfg, input_dir, out_file, verbose=False, accept_layout_warnings=False):
    sheet_w_mm = cfg['sheet_mm']['w']
    sheet_h_mm = cfg['sheet_mm']['h']
    page_w_mm  = cfg['page_mm']['w']
    page_h_mm  = cfg['page_mm']['h']
    rows, cols = cfg['grid']['rows'], cfg['grid']['cols']
    anchor     = cfg.get('sheet_anchor', 'center')

    # Per-gap: chấp nhận số đơn HOẶC array (validate length = cols-1 / rows-1)
    gap_x_list_mm = normalize_gaps(
        cfg['grid'].get('gap_x_mm', 0), cols - 1, 'gap_x_mm'
    )
    gap_y_list_mm = normalize_gaps(
        cfg['grid'].get('gap_y_mm', 0), rows - 1, 'gap_y_mm'
    )

    bleed_mm  = cfg.get('bleed_mm', 0)
    bleed_dpi = cfg.get('bleed_dpi', 300)

    tm = cfg.get('trim_mark', {})
    trim_enabled = tm.get('enabled', False)
    trim_line_w  = mm2pt(tm.get('line_width_mm', 0.3))
    trim_length  = mm2pt(tm.get('length_mm', 3))
    trim_offset  = mm2pt(tm.get('offset_mm', 0))

    grid_w_mm = cols * page_w_mm + sum(gap_x_list_mm)
    grid_h_mm = rows * page_h_mm + sum(gap_y_list_mm)
    mx_mm, my_mm = compute_margin(sheet_w_mm, sheet_h_mm,
                                   grid_w_mm, grid_h_mm, anchor)

    # Tính vị trí tích luỹ từng cột / hàng (theo per-gap)
    col_x_mm = [mx_mm]
    for i in range(cols - 1):
        col_x_mm.append(col_x_mm[-1] + page_w_mm + gap_x_list_mm[i])

    row_y_mm = [my_mm]
    for i in range(rows - 1):
        row_y_mm.append(row_y_mm[-1] + page_h_mm + gap_y_list_mm[i])

    bleed_pt = mm2pt(bleed_mm)

    doc  = fitz.open()
    page = doc.new_page(width=mm2pt(sheet_w_mm), height=mm2pt(sheet_h_mm))
    sheet_rect = page.rect

    log, placed, mismatch = [], 0, 0

    for r in range(rows):
        for c in range(cols):
            spec = matrix[r][c]
            if spec is None or spec == '' or spec == 0:
                continue
            try:
                num, rot = parse_page_spec(spec)
            except ValueError as e:
                raise ValueError(f"{side_key} R{r+1}C{c+1}: {e}")
            if num is None:
                continue

            pdf = cfg.get('_source_pdf') or input_dir / f"{num}.pdf"
            page_index = num - 1 if cfg.get('_source_pdf') else 0
            source_label = f"{pdf.name} trang {num}" if cfg.get('_source_pdf') else pdf.name
            if not pdf.exists():
                log.append(f"  ⚠️  R{r+1}C{c+1}: thiếu {pdf.name}")
                doc.close()
                return log, 0, 0

            x_mm = col_x_mm[c]
            y_mm = row_y_mm[r]
            cell_rect = fitz.Rect(
                mm2pt(x_mm), mm2pt(y_mm),
                mm2pt(x_mm + page_w_mm), mm2pt(y_mm + page_h_mm),
            )

            try:
                raw_w, raw_h, cell_warnings = place_pdf_into_cell(
                    page, pdf, cell_rect, rot, bleed_mm, bleed_dpi, accept_layout_warnings, page_index
                )
                for warning in cell_warnings:
                    log.append(f"  ⚠️  R{r+1}C{c+1} ({source_label}): {warning}")
                rot_m = f" @{rot}°" if rot else ""
                check_w, check_h = (raw_h, raw_w) if rot in (90, 270) else (raw_w, raw_h)
                dw = pt2mm(check_w) - page_w_mm
                dh = pt2mm(check_h) - page_h_mm
                if abs(dw) > PAGE_SIZE_TOLERANCE_MM or abs(dh) > PAGE_SIZE_TOLERANCE_MM:
                    mismatch += 1
                log.append(
                    f"  ✅ R{r+1}C{c+1} ← {source_label}{rot_m} "
                    f"({pt2mm(raw_w):.1f}×{pt2mm(raw_h):.1f} mm)"
                )
                placed += 1
            except Exception as e:
                log.append(f"  ❌ R{r+1}C{c+1} ({source_label}): {e}")
                doc.close()
                return log, 0, 0

            if trim_enabled:
                draw_trim_marks(
                    page, cell_rect,
                    trim_line_w, trim_length, trim_offset, bleed_pt,
                    is_left_edge=(c == 0),
                    is_right_edge=(c == cols - 1),
                    is_top_edge=(r == 0),
                    is_bottom_edge=(r == rows - 1),
                    sheet_rect=sheet_rect,
                )

    if placed == 0:
        doc.close()
        return log, 0, 0

    doc.save(str(out_file), garbage=4, deflate=True)
    doc.close()
    return log, placed, mismatch
