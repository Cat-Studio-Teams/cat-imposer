"""Điều phối cấu hình, bình bản và báo cáo."""

import argparse
import json
import sys
from pathlib import Path

from .common import (VERSION, TRAP_MM, EXIT_OK, EXIT_NO_CONFIG, EXIT_BAD_JSON,
                     EXIT_PARSE_ERROR, EXIT_ALL_FAILED, EXIT_MD5_FAIL, EXIT_BAD_ARGS,
                     resolve_dir, fingerprint, resolve_unique_path, parse_page_spec,
                     normalize_gaps, compute_margin)
from .cli import build_parser, parse_batch_list, parse_page_size, parse_matrix
from .layout import build_side
from .sheet_rotation import rotate_sheet
from .auto_back import apply_auto_back
from .cli_config import prepare_config

def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.bleed is not None and args.no_bleed:
        parser.error('--bleed và --no-bleed loại trừ nhau')
    if args.verbose and args.quiet:
        parser.error('--verbose và --quiet loại trừ nhau')
    json_mode = args.json_output
    text_mode = not json_mode
    result = {
        "status":     "success",
        "exit_code":  EXIT_OK,
        "version":    VERSION,
        "config":     {},
        "files_created": [],
        "summary": {
            "batches_processed": 0,
            "total_files":       0,
            "total_pages":       0,
            "total_mismatch":    0,
        },
        "verify_md5": {
            "status":        "skipped",
            "files_checked": 0,
            "files_changed": [],
        },
        "warnings": [],
        "errors":   [],
    }

    def fail(code, error_code, message, location=None):
        result["status"] = "error"
        result["exit_code"] = code
        result["errors"].append({
            "code": error_code,
            "message": message,
            "location": location,
        })
        if json_mode:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"❌ {error_code}: {message}", file=sys.stderr)
        sys.exit(code)
    if args.force:
        fail(EXIT_BAD_ARGS, "FORCE_DISABLED", "Không cho phép ghi đè file PDF")
    # Load JSON
    script_dir = Path(__file__).resolve().parent.parent
    cfg_path = script_dir / 'imposition.json'
    if not args.standalone and not cfg_path.exists():
        fail(EXIT_NO_CONFIG, "MISSING_JSON",
             f"Không tìm thấy imposition.json", str(cfg_path))
    try:
        if args.standalone:
            cfg_raw = {}
        else:
            with open(cfg_path, encoding='utf-8') as f:
                cfg_raw = json.load(f)
    except json.JSONDecodeError as e:
        fail(EXIT_BAD_JSON, "INVALID_JSON",
             f"JSON lỗi cú pháp: {e}", str(cfg_path))

    if not isinstance(cfg_raw, dict):
        fail(EXIT_BAD_JSON, "BAD_CONFIG", "JSON gốc phải là object", str(cfg_path))
    try:
        cfg_raw = prepare_config(args, cfg_raw)
    except ValueError as e:
        fail(EXIT_BAD_ARGS, 'BAD_CLI_LAYOUT', str(e))
    for key in ('input_dir', 'output_dir'):
        if not isinstance(cfg_raw.get(key), str) or not cfg_raw[key].strip():
            fail(EXIT_BAD_JSON, "BAD_CONFIG", f"{key} phải là đường dẫn không rỗng", key)
    for group, keys in (('sheet_mm', ('w', 'h')), ('page_mm', ('w', 'h')),
                        ('grid', ('cols', 'rows'))):
        values = cfg_raw.get(group)
        if not isinstance(values, dict):
            fail(EXIT_BAD_JSON, "BAD_CONFIG", f"{group} phải là object", group)
        for key in keys:
            value = values.get(key)
            if (isinstance(value, bool) or not isinstance(value, (int, float)) or
                    not 0 < value < float('inf') or
                    (group == 'grid' and not isinstance(value, int))):
                fail(EXIT_BAD_JSON, "BAD_CONFIG", f"{group}.{key} phải là số dương hợp lệ", f"{group}.{key}")

    try:
        batches_filter = parse_batch_list(args.batch) if args.batch else None
    except argparse.ArgumentTypeError as e:
        fail(EXIT_BAD_ARGS, "BAD_BATCH_LIST", str(e))
    sources = {}
    cfg = json.loads(json.dumps(cfg_raw))

    try:
        if args.page is not None:
            cfg['page_mm'] = parse_page_size(args.page)
        if args.front is not None or args.back is not None:
            sides = cfg.get('sides', [])
            sides = [sides] if isinstance(sides, dict) else sides
            if not isinstance(sides, list) or not sides:
                fail(EXIT_BAD_JSON, 'BAD_SIDES', 'JSON sides phải là array không rỗng')
            if batches_filter and len(batches_filter) != 1:
                fail(EXIT_BAD_ARGS, 'CLI_BATCH_REQUIRED', 'Chỉ chọn một batch khi nhập --front hoặc --back')
            if len(sides) > 1 and not batches_filter:
                fail(EXIT_BAD_ARGS, 'CLI_BATCH_REQUIRED', 'Chọn một batch bằng --batch khi JSON có nhiều batch')
            index = (batches_filter[0] - 1) if batches_filter else 0
            if index < 0 or index >= len(sides):
                fail(EXIT_BAD_ARGS, 'CLI_BATCH_REQUIRED', 'Batch được chọn không tồn tại')
            if not isinstance(sides[index], dict):
                fail(EXIT_BAD_JSON, 'BAD_BATCH', 'Batch phải là object')
            selected = dict(sides[index])
            if args.front is not None:
                selected['front'] = parse_matrix(args.front)
            if args.back is not None:
                selected['back'] = parse_matrix(args.back)
            sides[index] = selected
            cfg['sides'] = sides
        cfg = apply_auto_back(cfg, batches_filter, args.auto_back, args.back_rotation)
        if args.sheet_rotation is not None:
            cfg = rotate_sheet(cfg, args.sheet_rotation)
    except ValueError as e:
        fail(EXIT_BAD_ARGS, 'BAD_CLI_LAYOUT', str(e))
    if args.input:
        cfg['input_dir'] = args.input; sources['input_dir'] = 'cli'
    if args.source_pdf is not None:
        cfg['source_pdf'] = args.source_pdf
    if args.output:
        cfg['output_dir'] = args.output; sources['output_dir'] = 'cli'
    if args.bleed is not None:
        cfg['bleed_mm'] = args.bleed; sources['bleed_mm'] = 'cli'
    elif args.no_bleed:
        cfg['bleed_mm'] = 0; sources['bleed_mm'] = 'cli'
    if args.no_trim:
        cfg.setdefault('trim_mark', {})['enabled'] = False
        sources['trim_mark.enabled'] = 'cli'
    if args.no_verify:
        cfg['verify_md5'] = False; sources['verify_md5'] = 'cli'

    if 'trap_mm' in cfg_raw:
        if text_mode:
            print(f'⚠️  JSON có "trap_mm" — BỎ QUA (TRAP_MM = {TRAP_MM} mm cố định)')
        result["warnings"].append("JSON trap_mm bị bỏ qua — TRAP_MM cố định 0.5mm")

    input_dir  = resolve_dir(cfg_path.parent, cfg['input_dir'])
    output_dir = resolve_dir(cfg_path.parent, cfg['output_dir'])
    source_pdf = cfg.get('source_pdf')
    if source_pdf is not None:
        if not isinstance(source_pdf, str) or not source_pdf.strip():
            fail(EXIT_BAD_JSON, 'BAD_SOURCE_PDF', 'source_pdf phải là đường dẫn không rỗng', 'source_pdf')
        source_pdf = resolve_dir(input_dir, source_pdf)
        cfg['_source_pdf'] = source_pdf
    if output_dir.resolve() == input_dir.resolve():
        fail(EXIT_BAD_JSON, "SAME_INPUT_OUTPUT", "Thư mục input và output phải khác nhau")

    raw_sides = cfg.get('sides', [])
    if isinstance(raw_sides, dict):
        raw_sides = [raw_sides]
    if not isinstance(raw_sides, list) or not raw_sides:
        fail(EXIT_PARSE_ERROR, "BAD_SIDES",
             "JSON 'sides' phải là array không rỗng")

    sw, sh = cfg['sheet_mm']['w'], cfg['sheet_mm']['h']
    pw, ph = cfg['page_mm']['w'],  cfg['page_mm']['h']
    cols, rows = cfg['grid']['cols'], cfg['grid']['rows']

    # Per-gap: chuẩn hoá gap + validate
    try:
        gap_x_list = normalize_gaps(
            cfg['grid'].get('gap_x_mm', 0), cols - 1, 'gap_x_mm'
        )
        gap_y_list = normalize_gaps(
            cfg['grid'].get('gap_y_mm', 0), rows - 1, 'gap_y_mm'
        )
    except ValueError as e:
        fail(EXIT_BAD_JSON, "INVALID_GAP", str(e), str(cfg_path))

    bleed_mm = cfg.get('bleed_mm', 0)
    if (isinstance(bleed_mm, bool) or not isinstance(bleed_mm, (int, float)) or
            not 0 <= bleed_mm < float('inf')):
        fail(EXIT_BAD_JSON, "BAD_CONFIG", "bleed_mm phải là số không âm hữu hạn", "bleed_mm")
    grid_w = cols * pw + sum(gap_x_list)
    grid_h = rows * ph + sum(gap_y_list)
    if grid_w > sw or grid_h > sh:
        fail(EXIT_BAD_JSON, "GRID_TOO_LARGE",
             f"Lưới {grid_w:g}×{grid_h:g} mm lớn hơn tờ in {sw:g}×{sh:g} mm", "grid")
    margin_x, margin_y = compute_margin(sw, sh, grid_w, grid_h, cfg.get('sheet_anchor', 'center'))
    if (margin_x + 1e-9 < bleed_mm or margin_y + 1e-9 < bleed_mm or
            sw - grid_w - margin_x + 1e-9 < bleed_mm or
            sh - grid_h - margin_y + 1e-9 < bleed_mm):
        fail(EXIT_BAD_JSON, "BLEED_OUTSIDE_SHEET",
             f"Lưới và bleed {bleed_mm:g} mm không nằm trọn trong tờ in", "bleed_mm")

    # Cảnh báo bleed chồng tại gáy (gap = 0 + bleed > 0)
    if bleed_mm > 0:
        zero_gaps_x = sum(1 for g in gap_x_list if g == 0)
        zero_gaps_y = sum(1 for g in gap_y_list if g == 0)
        n_zero = zero_gaps_x + zero_gaps_y
        if n_zero > 0:
            result["warnings"].append(
                f"Có {n_zero} khe gap=0 (gáy) + bleed {bleed_mm}mm — "
                f"bleed 2 trang chồng nhau tại gáy"
            )
            if not json_mode:
                print(f"⚠️  Có {n_zero} khe gap=0 (gáy) + bleed {bleed_mm}mm — "
                      f"bleed 2 trang sẽ chồng nhau tại gáy.")
                print(f"   → Chấp nhận được nếu gáy là gấp (nếp che bleed).")
                print(f"   → Nếu cần chính xác, set bleed_mm=0 cho job này.")

    template = cfg.get('filename_template', 'imposed_{side}_{batch:03d}.pdf')
    verify_md5 = cfg.get('verify_md5', True) and not args.no_verify
    tm = cfg.get('trim_mark', {})

    result["config"] = {
        "sheet_mm": {"w": sw, "h": sh},
        "grid":     {"rows": rows, "cols": cols,
                     "gap_x_mm": gap_x_list, "gap_y_mm": gap_y_list},
        "page_mm":  {"w": pw, "h": ph},
        "bleed_mm": bleed_mm,
        "trap_mm":  TRAP_MM,
        "trim_mark_enabled": tm.get('enabled', False),
        "batch_filter": batches_filter,
        "side_filter":  args.side,
        "dry_run":      args.dry_run,
        "accept_layout_warnings": args.accept_layout_warnings,
        "sheet_rotation": args.sheet_rotation or 0,
        "auto_back": cfg.get('auto_back'),
        "sides": raw_sides,
        "source_pdf": str(source_pdf) if source_pdf else None,
    }

    needed = set()
    for bidx, batch in enumerate(raw_sides, start=1):
        if batches_filter and bidx not in batches_filter:
            continue
        if not isinstance(batch, dict):
            fail(EXIT_BAD_JSON, "BAD_BATCH", "Batch phải là object", f"batch {bidx}")
        for side in ('front', 'back'):
            if args.side != 'both' and side != args.side:
                continue
            if side not in batch:
                continue
            matrix = batch[side]
            if (not isinstance(matrix, list) or len(matrix) != rows or
                    any(not isinstance(row, list) or len(row) != cols for row in matrix)):
                fail(EXIT_BAD_JSON, "BAD_MATRIX", f"Matrix phải có kích thước {rows}×{cols}",
                     f"batch {bidx} {side}")
            for r, row in enumerate(matrix):
                for c, spec in enumerate(row):
                    if spec is None or spec == '' or spec == 0:
                        continue
                    try:
                        num, _ = parse_page_spec(spec)
                        if source_pdf and num is not None and num < 1:
                            fail(EXIT_BAD_JSON, 'BAD_PAGE_NUMBER', 'Số trang PDF phải từ 1 trở lên', f"batch {bidx} {side} R{r+1}C{c+1}")
                        if num:
                            needed.add(num)
                    except ValueError as e:
                        fail(EXIT_PARSE_ERROR, "ROTATION_PARSE",
                             str(e), f"batch {bidx} {side} R{r+1}C{c+1}")

    if source_pdf and args.dry_run:
        result['warnings'].append('Dry-run chưa kiểm tra số trang hoặc nội dung PDF nguồn')
    if text_mode and not args.quiet:
        print("=" * 64)
        print(f"imposer.py v{VERSION}")
        print(f"📄 Cấu hình  : {'CLI độc lập' if args.standalone else cfg_path}")
        print(f"📥 input     : {input_dir}{' [CLI]' if sources.get('input_dir') else ''}")
        print(f"📤 output    : {output_dir}{' [CLI]' if sources.get('output_dir') else ''}")
        print(f"📐 Sheet     : {sw} × {sh} mm")
        gap_x_disp = (f"{gap_x_list[0]:g}"
                      if len(set(gap_x_list)) == 1
                      else str([f"{g:g}" for g in gap_x_list]))
        gap_y_disp = (f"{gap_y_list[0]:g}"
                      if len(set(gap_y_list)) == 1
                      else str([f"{g:g}" for g in gap_y_list]))
        print(f"📐 Grid      : {cols}×{rows} trang, page {pw}×{ph}, "
              f"gap_x {gap_x_disp} / gap_y {gap_y_disp} mm")
        print(f"📐 Grid thực : {grid_w:.1f} × {grid_h:.1f} mm (dư: {sw-grid_w:+.1f} × {sh-grid_h:+.1f})")
        print(f"💧 Bleed     : {bleed_mm} mm{' [CLI]' if sources.get('bleed_mm') else ''} (trap {TRAP_MM} mm FIXED)")
        print(f"✂️  Trim mark : {'BẬT' if tm.get('enabled', False) else 'TẮT'}{' [CLI]' if sources.get('trim_mark.enabled') else ''}")
        print(f"📄 Template  : {template}")
        print(f"🔐 Verify    : {'BẬT' if verify_md5 else 'TẮT'}{' [CLI]' if sources.get('verify_md5') else ''}")
        print(f"📦 {len(raw_sides)} batch")
        if batches_filter:
            print(f"🎯 Batch filter : {batches_filter}")
        if args.side != 'both':
            print(f"🎯 Side filter  : {args.side}")
        if args.dry_run:
            print(f"🔍 DRY-RUN — không tạo file")
        print("=" * 64)

    fp_before = {}
    if verify_md5 and not args.dry_run:
        if text_mode and not args.quiet:
            print(f"\n🔐 Snapshot MD5 {len(needed)} file...")
        for p_path in sorted({source_pdf or input_dir / f"{num}.pdf" for num in needed}):
            if p_path.exists():
                try:
                    fp_before[p_path] = fingerprint(p_path)
                except OSError as e:
                    fail(EXIT_ALL_FAILED, "SOURCE_READ_ERROR", str(e), p_path.name)
        if text_mode and not args.quiet:
            print(f"   ✅ Xong")

    total_placed = total_mismatch = 0
    generated = []
    batches_processed = 0
    incomplete = False

    if not args.dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)

    for bidx, batch in enumerate(raw_sides, start=1):
        if batches_filter and bidx not in batches_filter:
            continue

        if text_mode and not args.quiet:
            print(f"\n{'─' * 64}\n📄 BATCH {bidx:03d}\n{'─' * 64}")

        sides_to_run = ['front', 'back'] if args.side == 'both' else [args.side]
        batch_placed = 0

        for side in sides_to_run:
            if side not in batch:
                continue
            matrix = batch[side]
            if len(matrix) != rows or any(len(r) != cols for r in matrix):
                result["warnings"].append(
                    f"batch {bidx} {side}: matrix sai shape {rows}×{cols}"
                )
                if text_mode:
                    print(f"  ❌ {side}: matrix không đúng {rows}×{cols}")
                continue

            out_name = template.format(side=side, batch=bidx)
            out_path = output_dir / out_name
            if out_path.resolve().parent != output_dir.resolve():
                fail(EXIT_BAD_JSON, "BAD_OUTPUT_PATH", "Tên output phải nằm trong thư mục output")
            if not args.force:
                out_path = resolve_unique_path(out_path)
                if out_path.name != out_name and text_mode and not args.quiet:
                    print(f"  ⚠️  {out_name} tồn tại → {out_path.name}")

            if args.dry_run:
                if text_mode and not args.quiet:
                    print(f"  [DRY] {side.upper()} → {out_path.name}")
                for row in matrix:
                    for spec in row:
                        if spec is None or spec == '' or spec == 0:
                            continue
                        try:
                            num, _ = parse_page_spec(spec)
                            if num and (source_pdf or input_dir / f"{num}.pdf").exists():
                                total_placed += 1
                                batch_placed += 1
                            elif num:
                                incomplete = True
                                result["warnings"].append(f"batch {bidx} {side}: thiếu {(source_pdf.name if source_pdf else f'{num}.pdf')}")
                        except ValueError:
                            pass
                continue

            if text_mode and not args.quiet:
                print(f"\n  ┌─ {side.upper()} → {out_path.name}")
            try:
                log, placed, mism = build_side(
                    side, matrix, cfg, input_dir, out_path, args.verbose,
                    args.accept_layout_warnings
                )
            except ValueError as e:
                fail(EXIT_PARSE_ERROR, "BUILD_ERROR", str(e),
                     f"batch {bidx} {side}")

            for line in log:
                if '⚠️' in line or '❌' in line:
                    result["warnings"].append(
                        f"batch {bidx} {side}: {line.strip()}"
                    )
                if 'thiếu ' in line or '❌' in line:
                    incomplete = True

            if text_mode:
                if args.verbose:
                    for line in log:
                        print(f"  │ {line}")
                else:
                    for line in log:
                        if '❌' in line or '⚠️' in line:
                            print(f"  │ {line}")

            if placed:
                mb = out_path.stat().st_size / (1024 * 1024)
                if text_mode:
                    print(f"  └─ 💾 {out_path.name} — {mb:.1f} MB — "
                          f"{placed} trang ({mism} lệch)")
                result["files_created"].append({
                    "name":          out_path.name,
                    "path":          str(out_path),
                    "size_bytes":    out_path.stat().st_size,
                    "size_mb":       round(mb, 2),
                    "pages_placed":  placed,
                    "mismatch_count": mism,
                    "side":          side,
                    "batch":         bidx,
                })
                generated.append((out_path.name, mb, placed))
                total_placed   += placed
                total_mismatch += mism
                batch_placed   += placed
            else:
                if text_mode:
                    print(f"  └─ ⚠️  Không place được trang nào")
                result["warnings"].append(
                    f"batch {bidx} {side}: 0 trang placed"
                )

        if batch_placed > 0:
            batches_processed += 1

    if verify_md5 and not args.dry_run:
        if text_mode and not args.quiet:
            print(f"\n{'=' * 64}\n🔐 Verify MD5...")
        changed = []
        checked = 0
        for p_path in sorted(fp_before):
            try:
                current = fingerprint(p_path)
                checked += 1
            except OSError:
                changed.append(p_path.name)
                continue
            if current != fp_before[p_path]:
                changed.append(p_path.name)
        result["verify_md5"] = {
            "status":        "failed" if changed else "passed",
            "files_checked": checked,
            "files_changed": changed,
        }
        if changed:
            if text_mode:
                print(f"❌ CẢNH BÁO: {len(changed)} file gốc BỊ THAY ĐỔI:")
                for n in changed:
                    print(f"   • {n}")
            fail(EXIT_MD5_FAIL, "MD5_FAILED",
                 f"{len(changed)} file gốc bị thay đổi",
                 ", ".join(changed))
        if text_mode and not args.quiet:
            print(f"   ✅ {checked} file gốc đã kiểm tra KHÔNG thay đổi")

    result["summary"] = {
        "batches_processed": batches_processed,
        "total_files":       len(result["files_created"]),
        "total_pages":       total_placed,
        "total_mismatch":    total_mismatch,
    }

    if not args.dry_run and not result["files_created"]:
        fail(EXIT_ALL_FAILED, "ALL_FAILED", "Không tạo được file output nào; kiểm tra warnings")

    if args.dry_run and not incomplete:
        result["status"] = "dry-run"
    elif incomplete:
        result["status"] = "error"
        result["exit_code"] = EXIT_ALL_FAILED
        result["errors"].append({"code": "INCOMPLETE_OUTPUT", "message": "Có trang không xử lý được; kiểm tra warnings", "location": None})

    if json_mode:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif not args.quiet:
        print(f"\n{'=' * 64}")
        if args.dry_run:
            print(f"{'❌ DRY-RUN CHƯA ĐẠT' if incomplete else '🔍 DRY-RUN'}: dự kiến {total_placed} trang, "
                  f"{batches_processed} batch")
            if not incomplete:
                print(f"   Chạy lại không có --dry-run để tạo file thật.")
        else:
            print("❌ CHƯA HOÀN TẤT" if incomplete else "🎉 HOÀN TẤT")
            print(f"   Batch xử lý : {batches_processed}")
            print(f"   File tạo ra : {len(generated)}")
            print(f"   Tổng trang  : {total_placed} ({total_mismatch} lệch)")
            for name, mb, n in generated:
                print(f"   • {name:<32} {mb:>7.1f} MB ({n} trang)")
        print("=" * 64)

    sys.exit(result["exit_code"])
