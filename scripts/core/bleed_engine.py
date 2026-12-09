"""Bộ tạo bleed tích hợp dùng bởi imposer."""

import io
import fitz
from PIL import Image, ImageOps

PT_PER_MM = 72.0 / 25.4


def add_mirror_edge_cmyk(
    source_page: fitz.Page,
    target_page: fitz.Page,
    clip_rect: fitz.Rect,
    target_rect: fitz.Rect,
    dpi: int = 300,
    flip_x: bool = False,
    flip_y: bool = False,
) -> None:
    """Trích xuất dải pixel sát mép ở hệ màu CMYK, lật gương và chèn vào vùng lề bù."""
    pix = source_page.get_pixmap(
        clip=clip_rect,
        dpi=dpi,
        colorspace=fitz.csCMYK,
        alpha=False
    )

    img = Image.frombytes("CMYK", [pix.width, pix.height], pix.samples)
    if flip_x:
        img = ImageOps.mirror(img)
    if flip_y:
        img = ImageOps.flip(img)

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="TIFF")
    img_stream = img_byte_arr.getvalue()

    target_page.insert_image(target_rect, stream=img_stream, keep_proportion=False)

    img_byte_arr.close()
    img.close()
    del pix

def generate_page_with_bleed(
    source_doc: fitz.Document,
    source_page_index: int,
    target_doc: fitz.Document,
    bleed_mm: float = 2.0,
    trap_mm: float = 0.5,
    dpi: int = 300,
) -> fitz.Page:
    """Tạo một trang mới có tràn lề bù gương và chồng mí (Trapping) chuẩn Offset."""
    page = source_doc[source_page_index]

    orig_rot = page.rotation
    if orig_rot != 0:
        page.set_rotation(0)

    ox0, oy0, ox1, oy1 = page.cropbox if not page.cropbox.is_empty else page.rect
    w, h = ox1 - ox0, oy1 - oy0

    val_bleed = bleed_mm * PT_PER_MM
    val_trap = trap_mm * PT_PER_MM

    new_w = w + (val_bleed * 2)
    new_h = h + (val_bleed * 2)

    new_page = target_doc.new_page(width=new_w, height=new_h)
    new_page.set_bleedbox(new_page.rect)

    nx0, ny0 = val_bleed, val_bleed
    nx1, ny1 = val_bleed + w, val_bleed + h
    trim_rect = fitz.Rect(nx0, ny0, nx1, ny1)
    new_page.set_trimbox(trim_rect)

    if val_bleed > 0:
        bt = val_bleed + val_trap

        # Cạnh Trái
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox0, oy0, ox0 + bt, oy1),
            target_rect=fitz.Rect(nx0 - val_bleed, ny0, nx0 + val_trap, ny1),
            dpi=dpi, flip_x=True
        )
        # Cạnh Phải
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox1 - bt, oy0, ox1, oy1),
            target_rect=fitz.Rect(nx1 - val_trap, ny0, nx1 + val_bleed, ny1),
            dpi=dpi, flip_x=True
        )
        # Cạnh Trên
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox0, oy0, ox1, oy0 + bt),
            target_rect=fitz.Rect(nx0, ny0 - val_bleed, nx1, ny0 + val_trap),
            dpi=dpi, flip_y=True
        )
        # Cạnh Dưới
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox0, oy1 - bt, ox1, oy1),
            target_rect=fitz.Rect(nx0, ny1 - val_trap, nx1, ny1 + val_bleed),
            dpi=dpi, flip_y=True
        )

        # Góc Trên-Trái
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox0, oy0, ox0 + bt, oy0 + bt),
            target_rect=fitz.Rect(nx0 - val_bleed, ny0 - val_bleed, nx0 + val_trap, ny0 + val_trap),
            dpi=dpi, flip_x=True, flip_y=True
        )
        # Góc Trên-Phải
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox1 - bt, oy0, ox1, oy0 + bt),
            target_rect=fitz.Rect(nx1 - val_trap, ny0 - val_bleed, nx1 + val_bleed, ny0 + val_trap),
            dpi=dpi, flip_x=True, flip_y=True
        )
        # Góc Dưới-Trái
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox0, oy1 - bt, ox0 + bt, oy1),
            target_rect=fitz.Rect(nx0 - val_bleed, ny1 - val_trap, nx0 + val_trap, ny1 + val_bleed),
            dpi=dpi, flip_x=True, flip_y=True
        )
        # Góc Dưới-Phải
        add_mirror_edge_cmyk(
            page, new_page,
            clip_rect=fitz.Rect(ox1 - bt, oy1 - bt, ox1, oy1),
            target_rect=fitz.Rect(nx1 - val_trap, ny1 - val_trap, nx1 + val_bleed, ny1 + val_bleed),
            dpi=dpi, flip_x=True, flip_y=True
        )

    if orig_rot != 0:
        page.set_rotation(orig_rot)

    new_page.show_pdf_page(trim_rect, source_doc, page.number, overlay=True)

    return new_page
