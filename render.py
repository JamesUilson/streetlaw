# -*- coding: utf-8 -*-
"""Sertifikat rasmini chizish: matnlar + QR kod shablon ustiga."""
import io
import os
import time

import qrcode
from PIL import Image, ImageDraw, ImageFont

import db
from config import FONTS_DIR, PREVIEW_WIDTH, TZ_OFFSET

# Chiziladigan elementlar va ularning nomlari
ELEMENTS = ["name", "number", "qr", "date", "extra"]
ELEMENT_TITLES = {
    "name": "👤 Ism familiya",
    "number": "🔢 Sertifikat raqami",
    "qr": "🔳 QR kod",
    "date": "📅 Sana",
    "extra": "✍️ Qo'shimcha matn",
}
TEXT_ELEMENTS = ("name", "number", "date", "extra")


def default_cfg(element, tw=2000, th=1414):
    """Shablon o'lchamiga qarab boshlang'ich joylashuv."""
    base = {
        "enabled": element in ("name", "number", "qr"),
        "x": tw // 2,
        "y": th // 2,
        "align": "center",
        "valign": "middle",
        "font": "DejaVuSans-Bold.ttf",
        "font_size": max(20, th // 16),
        "color": "#1F2937",
        "angle": 0,
        "max_width": int(tw * 0.8),
        "upper": False,
        "text": "",
        "size": max(80, th // 8),
        "qr_bg": "transparent",
    }
    if element == "name":
        base.update(y=int(th * 0.52), font_size=max(24, th // 12), color="#0F172A")
    elif element == "number":
        base.update(
            x=int(tw * 0.14), y=int(th * 0.90), align="left",
            font_size=max(14, th // 34), color="#475569", text="№ {no}",
            font="DejaVuSans.ttf", max_width=int(tw * 0.4),
        )
    elif element == "date":
        base.update(
            x=int(tw * 0.86), y=int(th * 0.90), align="right",
            font_size=max(14, th // 34), color="#475569", text="{date}",
            font="DejaVuSans.ttf", max_width=int(tw * 0.4),
        )
    elif element == "qr":
        base.update(x=int(tw * 0.90), y=int(th * 0.16), size=max(80, th // 7))
    elif element == "extra":
        base.update(
            y=int(th * 0.66), font_size=max(14, th // 30),
            color="#475569", text="", font="DejaVuSans.ttf",
        )
    return base


def get_cfg(element, tw=None, th=None):
    cfg = db.get_layout(element)
    if not cfg:
        tw = tw or int(db.get_setting("template_w", "2000") or 2000)
        th = th or int(db.get_setting("template_h", "1414") or 1414)
        cfg = default_cfg(element, tw, th)
        db.save_layout(element, cfg)
    else:
        base = default_cfg(element, tw or 2000, th or 1414)
        base.update(cfg)
        cfg = base
    return cfg


# ---------------- shriftlar ----------------
def list_fonts():
    try:
        files = sorted(
            f for f in os.listdir(FONTS_DIR) if f.lower().endswith((".ttf", ".otf"))
        )
    except OSError:
        files = []
    return files


def font_path(name):
    p = os.path.join(FONTS_DIR, name or "")
    if os.path.exists(p):
        return p
    fonts = list_fonts()
    if fonts:
        return os.path.join(FONTS_DIR, fonts[0])
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(p):
            return p
    return None


def load_font(name, size):
    p = font_path(name)
    size = max(6, int(size))
    if p:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


# ---------------- yordamchi ----------------
def _hex(color, default=(0, 0, 0, 255)):
    try:
        c = str(color).strip()
        if not c.startswith("#"):
            c = "#" + c
        c = c.lstrip("#")
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        if len(c) == 6:
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
        if len(c) == 8:
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4, 6))
    except Exception:
        pass
    return default


def _text_size(text, font):
    img = Image.new("RGB", (1, 1))
    d = ImageDraw.Draw(img)
    bbox = d.textbbox((0, 0), text, font=font)
    return bbox


def _fit_font(text, cfg):
    """max_width dan oshib ketmasligi uchun shriftni kichraytiradi."""
    size = int(cfg.get("font_size", 40))
    max_w = int(cfg.get("max_width", 0) or 0)
    font = load_font(cfg.get("font"), size)
    if max_w <= 0 or not text:
        return font
    for _ in range(80):
        bbox = _text_size(text, font)
        if (bbox[2] - bbox[0]) <= max_w or size <= 8:
            break
        size = max(8, int(size * 0.94))
        font = load_font(cfg.get("font"), size)
    return font


def make_qr(data, size, fg="#000000", bg="transparent"):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    px = img.load()
    fgc = _hex(fg)
    transparent = str(bg).lower() in ("transparent", "none", "")
    bgc = (255, 255, 255, 0) if transparent else _hex(bg)
    w, h = img.size
    for y in range(h):
        for x in range(w):
            px[x, y] = fgc if px[x, y][0] < 128 else bgc
    size = max(24, int(size))
    return img.resize((size, size), Image.NEAREST)


def _anchor_xy(cfg, w, h):
    x, y = int(cfg["x"]), int(cfg["y"])
    align = cfg.get("align", "center")
    valign = cfg.get("valign", "middle")
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    if valign == "middle":
        y -= h // 2
    elif valign == "bottom":
        y -= h
    return x, y


def draw_text_element(canvas, cfg, text):
    if not text:
        return None
    if cfg.get("upper"):
        text = text.upper()
    font = _fit_font(text, cfg)
    bbox = _text_size(text, font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad = max(4, int(font.size * 0.35)) if hasattr(font, "size") else 6
    layer = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=_hex(cfg.get("color")))
    angle = float(cfg.get("angle", 0) or 0)
    if angle:
        layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    x, y = _anchor_xy(cfg, layer.width, layer.height)
    canvas.alpha_composite(layer, (x, y))
    return (x, y, x + layer.width, y + layer.height)


def draw_qr_element(canvas, cfg, data):
    img = make_qr(data, cfg.get("size", 300), cfg.get("color", "#000000"),
                  cfg.get("qr_bg", "transparent"))
    angle = float(cfg.get("angle", 0) or 0)
    if angle:
        img = img.rotate(angle, expand=True, resample=Image.NEAREST)
    x, y = _anchor_xy(cfg, img.width, img.height)
    canvas.alpha_composite(img, (x, y))
    return (x, y, x + img.width, y + img.height)


def _template_image():
    path = db.get_setting("template_path", "")
    if path and os.path.exists(path):
        img = Image.open(path).convert("RGBA")
        return img
    # Shablon yo'q bo'lsa - oddiy oq fon
    img = Image.new("RGBA", (2000, 1414), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, 1960, 1374], outline=(200, 200, 200, 255), width=6)
    return img


def local_date(ts=None):
    ts = ts or time.time()
    fmt = db.get_setting("date_format", "%d.%m.%Y") or "%d.%m.%Y"
    return time.strftime(fmt, time.gmtime(ts + TZ_OFFSET * 3600))


def build_context(full_name, cert_no, issued_at=None):
    d = local_date(issued_at)
    return {
        "name": full_name or "",
        "no": cert_no or "",
        "date": d,
        "year": d[-4:],
    }


def render(full_name, cert_no, qr_data, issued_at=None,
           highlight=None, grid=False, preview=False):
    """Sertifikatni chizadi va PIL Image qaytaradi."""
    canvas = _template_image()
    tw, th = canvas.size
    ctx = build_context(full_name, cert_no, issued_at)
    boxes = {}

    for el in ELEMENTS:
        cfg = get_cfg(el, tw, th)
        if not cfg.get("enabled"):
            continue
        try:
            if el == "qr":
                boxes[el] = draw_qr_element(canvas, cfg, qr_data)
            else:
                if el == "name":
                    text = ctx["name"]
                else:
                    tpl = cfg.get("text") or ("{%s}" % ("no" if el == "number" else el))
                    text = tpl.format(**ctx)
                boxes[el] = draw_text_element(canvas, cfg, text)
        except Exception as e:  # bitta element xato bo'lsa qolganlari chizilaveradi
            print("[render] %s elementida xato: %s" % (el, e))

    if grid:
        _draw_grid(canvas)
    if highlight:
        _draw_highlight(canvas, get_cfg(highlight, tw, th), boxes.get(highlight))

    if preview:
        if canvas.width > PREVIEW_WIDTH:
            ratio = PREVIEW_WIDTH / canvas.width
            canvas = canvas.resize(
                (PREVIEW_WIDTH, max(1, int(canvas.height * ratio))), Image.LANCZOS
            )
    return canvas


# ---------------- editor uchun ustama chiziqlar ----------------
GRID_COLS = 16


def grid_dims(tw, th):
    cell = tw / GRID_COLS
    rows = max(1, int(round(th / cell)))
    return GRID_COLS, rows, cell, th / rows


def grid_cell_center(tw, th, col_letter, row_num):
    cols, rows, cw, ch = grid_dims(tw, th)
    ci = ord(col_letter.upper()) - ord("A")
    ri = int(row_num) - 1
    if not (0 <= ci < cols and 0 <= ri < rows):
        return None
    return int((ci + 0.5) * cw), int((ri + 0.5) * ch)


def _draw_grid(canvas):
    tw, th = canvas.size
    cols, rows, cw, ch = grid_dims(tw, th)
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    lw = max(1, tw // 900)
    for i in range(cols + 1):
        x = int(i * cw)
        d.line([(x, 0), (x, th)], fill=(255, 0, 90, 110), width=lw)
    for j in range(rows + 1):
        y = int(j * ch)
        d.line([(0, y), (tw, y)], fill=(255, 0, 90, 110), width=lw)
    fsize = max(12, int(min(cw, ch) * 0.3))
    font = load_font("DejaVuSans-Bold.ttf", fsize)
    for j in range(rows):
        for i in range(cols):
            label = "%s%d" % (chr(ord("A") + i), j + 1)
            d.text((int(i * cw) + lw * 3, int(j * ch) + lw * 3), label,
                   font=font, fill=(255, 0, 90, 200))
    canvas.alpha_composite(overlay)


def _draw_highlight(canvas, cfg, box):
    tw, th = canvas.size
    d = ImageDraw.Draw(canvas, "RGBA")
    lw = max(2, tw // 500)
    x, y = int(cfg["x"]), int(cfg["y"])
    # Nishon (crosshair)
    r = max(20, tw // 40)
    d.line([(x - r, y), (x + r, y)], fill=(0, 140, 255, 230), width=lw)
    d.line([(x, y - r), (x, y + r)], fill=(0, 140, 255, 230), width=lw)
    d.ellipse([x - lw * 3, y - lw * 3, x + lw * 3, y + lw * 3],
              fill=(0, 140, 255, 230))
    if box:
        d.rectangle(list(box), outline=(0, 140, 255, 200), width=lw)


# ---------------- fayllarga saqlash ----------------
def to_png_bytes(img):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def to_jpeg_bytes(img, quality=88):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def to_pdf_bytes(img, dpi=200):
    buf = io.BytesIO()
    rgb = img.convert("RGB")
    rgb.save(buf, "PDF", resolution=dpi)
    return buf.getvalue()
