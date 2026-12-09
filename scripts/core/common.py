"""Hằng số và hàm hỗ trợ bình bản."""

import hashlib
import math
import os
from pathlib import Path

VERSION = "6.1"
MM_TO_PT = 72.0 / 25.4
TRAP_MM = 0.5
EXIT_OK          = 0
EXIT_NO_CONFIG   = 1
EXIT_BAD_JSON    = 2
EXIT_PARSE_ERROR = 3
EXIT_ALL_FAILED  = 4
EXIT_MD5_FAIL    = 5
EXIT_BAD_ARGS    = 6
EXIT_TRIM_ERROR  = 7


def mm2pt(v): return v * MM_TO_PT

def pt2mm(v): return v / MM_TO_PT

def resolve_dir(base, raw):
    p = Path(raw)
    return p if p.is_absolute() else (base / p).resolve()

def fingerprint(path, chunk=65536):
    st = os.stat(path)
    h = hashlib.md5()
    with open(path, 'rb') as f:
        while True:
            data = f.read(chunk)
            if not data:
                break
            h.update(data)
    return (h.hexdigest(), st.st_size, st.st_mtime_ns)

def resolve_unique_path(path):
    if not path.exists():
        return path
    stem, ext, parent = path.stem, path.suffix, path.parent
    v = 2
    while True:
        c = parent / f"{stem}_v{v:03d}{ext}"
        if not c.exists():
            return c
        v += 1

def parse_page_spec(spec):
    if spec is None:
        return None, 0
    if isinstance(spec, bool):
        raise ValueError(f"spec không hợp lệ: {spec!r}")
    if isinstance(spec, (int, float)):
        if int(spec) != spec:
            raise ValueError(f"spec không phải integer: {spec!r}")
        return int(spec), 0
    if not isinstance(spec, str):
        raise ValueError(f"spec không hợp lệ: {spec!r}")

    s = spec.strip()
    if not s:
        return None, 0

    if '@' in s:
        parts = s.split('@')
        if len(parts) != 2:
            raise ValueError(f"'{spec}': phải có đúng 1 dấu @")
        num_str, rot_str = parts
        if not num_str:
            raise ValueError(f"'{spec}': thiếu số trang trước @")
        if not rot_str:
            raise ValueError(f"'{spec}': thiếu góc xoay sau @ (hợp lệ: @90/@180/@270)")
        try:
            num, rot = int(num_str), int(rot_str)
        except ValueError:
            raise ValueError(f"'{spec}': số và góc xoay phải là số nguyên")
        if rot not in (-270, -180, -90, 90, 180, 270):
            raise ValueError(f"'{spec}': góc xoay {rot}° không hợp lệ, chỉ nhận ±90/±180/±270")
        return num, rot % 360

    if '*' in s:
        parts = s.split('*')
        if len(parts) != 2:
            raise ValueError(f"'{spec}': phải có đúng 1 dấu *")
        num_str, rest = parts
        if rest and rest != '180':
            raise ValueError(f"'{spec}': sau * chỉ nhận '180' hoặc để trống")
        try:
            num = int(num_str)
        except ValueError:
            raise ValueError(f"'{spec}': '{num_str}' không phải số nguyên")
        return num, 180

    try:
        return int(s), 0
    except ValueError:
        raise ValueError(f"'{spec}': '{s}' không phải số nguyên")

def compute_margin(sheet_w, sheet_h, grid_w, grid_h, anchor):
    if anchor == 'top_left':      return 0, 0
    if anchor == 'top_right':     return sheet_w - grid_w, 0
    if anchor == 'bottom_left':   return 0, sheet_h - grid_h
    if anchor == 'bottom_right':  return sheet_w - grid_w, sheet_h - grid_h
    return (sheet_w - grid_w) / 2, (sheet_h - grid_h) / 2

def normalize_gaps(gap_spec, count, axis_name='gap'):
    """
    Chuẩn hoá gap thành list đúng `count` phần tử.
    - Số đơn (int/float) → nhân bản thành list
    - List đúng count     → giữ nguyên
    - List sai count      → raise ValueError
    - Giá trị âm          → raise ValueError
    """
    if count == 0:
        return []
    if isinstance(gap_spec, (int, float)) and not isinstance(gap_spec, bool):
        if not math.isfinite(gap_spec) or gap_spec < 0:
            raise ValueError(f"{axis_name}: không thể âm ({gap_spec})")
        return [float(gap_spec)] * count
    if isinstance(gap_spec, list):
        if len(gap_spec) != count:
            raise ValueError(
                f"{axis_name}: cần {count} giá trị "
                f"(cho {count} khe giữa {count+1} ô), "
                f"có {len(gap_spec)}"
            )
        for i, v in enumerate(gap_spec):
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                raise ValueError(
                    f"{axis_name}[{i}]: '{v}' phải là số"
                )
            if not math.isfinite(v) or v < 0:
                raise ValueError(
                    f"{axis_name}[{i}]: không thể âm ({v})"
                )
        return [float(g) for g in gap_spec]
    raise ValueError(
        f"{axis_name}: phải là số hoặc list, "
        f"không phải {type(gap_spec).__name__}"
    )
