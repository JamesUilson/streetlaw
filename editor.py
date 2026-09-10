# -*- coding: utf-8 -*-
"""Sertifikat elementlarini vizual joylashtirish (Canva uslubidagi editor).

Admin strelkalar bilan elementni suradi, har bosishda jonli preview yangilanadi.
Koordinatani qo'lda ham ("1200 800") yoki to'r katagi bo'yicha ("F7") kiritish mumkin.
"""
import asyncio
import re

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (BufferedInputFile, CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, InputMediaPhoto, Message)

import db
import render
import utils

router = Router()

STEPS = [1, 5, 10, 25, 50, 100, 250]
COLORS = [
    ("⚫️ Qora", "#111827"), ("⚪️ Oq", "#FFFFFF"), ("🔵 Ko'k", "#12305A"),
    ("🟡 Oltin", "#C8A44D"), ("🔴 Qizil", "#B91C1C"), ("🟢 Yashil", "#166534"),
    ("🟣 Siyoh", "#4C1D95"), ("⚙️ Kulrang", "#475569"),
]
ALIGNS = ["left", "center", "right"]
VALIGNS = ["top", "middle", "bottom"]
ALIGN_UZ = {"left": "chap", "center": "markaz", "right": "o'ng"}
VALIGN_UZ = {"top": "yuqori", "middle": "o'rta", "bottom": "past"}

# Har bir admin uchun editor holati (xotirada, yengil)
SESSIONS = {}


class EdText(StatesGroup):
    value = State()
    color = State()


def sess(uid):
    return SESSIONS.setdefault(uid, {"step": 25, "grid": False, "el": None})


def tpl_size():
    w = int(db.get_setting("template_w", "2000") or 2000)
    h = int(db.get_setting("template_h", "1414") or 1414)
    return w, h


def sample_data():
    return {
        "name": "Baxtiyor Baxodirov",
        "no": db.next_cert_no(),
    }


# ---------------- klaviaturalar ----------------
def elements_kb():
    rows = []
    for el in render.ELEMENTS:
        cfg = render.get_cfg(el, *tpl_size())
        mark = "🟢" if cfg.get("enabled") else "⚪️"
        rows.append([InlineKeyboardButton(
            text="%s %s" % (mark, render.ELEMENT_TITLES[el]),
            callback_data="ed:el:%s" % el)])
    rows.append([InlineKeyboardButton(text="🧪 To'liq test sertifikat", callback_data="ed:test")])
    rows.append([InlineKeyboardButton(text="♻️ Hammasini tiklash", callback_data="ed:resetall")])
    rows.append([InlineKeyboardButton(text="⬅️ Admin panel", callback_data="a:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def editor_kb(el, uid):
    s = sess(uid)
    cfg = render.get_cfg(el, *tpl_size())
    is_text = el in render.TEXT_ELEMENTS
    size_label = "%d" % (cfg["font_size"] if is_text else cfg["size"])
    rows = [
        [InlineKeyboardButton(text="⬅️", callback_data="ed:mv:%s:-1:0" % el),
         InlineKeyboardButton(text="⬆️", callback_data="ed:mv:%s:0:-1" % el),
         InlineKeyboardButton(text="⬇️", callback_data="ed:mv:%s:0:1" % el),
         InlineKeyboardButton(text="➡️", callback_data="ed:mv:%s:1:0" % el)],
        [InlineKeyboardButton(text="📏 Qadam: %d px" % s["step"], callback_data="ed:step:%s" % el),
         InlineKeyboardButton(text="🎯 Markazga", callback_data="ed:center:%s" % el)],
        [InlineKeyboardButton(text="➖", callback_data="ed:size:%s:-1" % el),
         InlineKeyboardButton(text="🔠 %s" % size_label, callback_data="ed:nop"),
         InlineKeyboardButton(text="➕", callback_data="ed:size:%s:1" % el)],
        [InlineKeyboardButton(text="🎨 Rang", callback_data="ed:color:%s" % el)],
    ]
    if is_text:
        rows[3].append(InlineKeyboardButton(text="🅰 Shrift", callback_data="ed:font:%s" % el))
        rows.append([
            InlineKeyboardButton(text="↔️ %s" % ALIGN_UZ[cfg["align"]],
                                 callback_data="ed:align:%s" % el),
            InlineKeyboardButton(text="↕️ %s" % VALIGN_UZ[cfg["valign"]],
                                 callback_data="ed:valign:%s" % el),
            InlineKeyboardButton(text="🔠 AA" if cfg.get("upper") else "🔡 Aa",
                                 callback_data="ed:upper:%s" % el),
        ])
        rows.append([
            InlineKeyboardButton(text="📐 Kenglik −", callback_data="ed:mw:%s:-1" % el),
            InlineKeyboardButton(text="%d px" % cfg["max_width"], callback_data="ed:nop"),
            InlineKeyboardButton(text="📐 Kenglik +", callback_data="ed:mw:%s:1" % el),
        ])
        if el != "name":
            rows.append([InlineKeyboardButton(text="📝 Matn shabloni",
                                              callback_data="ed:text:%s" % el)])
    rows.append([
        InlineKeyboardButton(text="🔄 ↺", callback_data="ed:angle:%s:-1" % el),
        InlineKeyboardButton(text="%d°" % int(cfg.get("angle", 0)), callback_data="ed:nop"),
        InlineKeyboardButton(text="🔄 ↻", callback_data="ed:angle:%s:1" % el),
    ])
    rows.append([
        InlineKeyboardButton(text="⌨️ Koordinata", callback_data="ed:xy:%s" % el),
        InlineKeyboardButton(text="🔲 To'r: %s" % ("YOQ" if s["grid"] else "o'chiq"),
                             callback_data="ed:grid:%s" % el),
    ])
    rows.append([
        InlineKeyboardButton(text="🟢 Yoqilgan" if cfg["enabled"] else "⚪️ O'chirilgan",
                             callback_data="ed:on:%s" % el),
        InlineKeyboardButton(text="🧪 Test", callback_data="ed:test"),
        InlineKeyboardButton(text="♻️", callback_data="ed:reset:%s" % el),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Elementlar", callback_data="ed:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def caption(el, uid):
    cfg = render.get_cfg(el, *tpl_size())
    w, h = tpl_size()
    s = sess(uid)
    lines = [
        "🎯 <b>%s</b>" % render.ELEMENT_TITLES[el],
        "📍 X: <code>%d</code>   Y: <code>%d</code>   (shablon %dx%d)" % (cfg["x"], cfg["y"], w, h),
    ]
    if el in render.TEXT_ELEMENTS:
        lines.append("🅰 %s · %d px · %s" % (cfg["font"], cfg["font_size"], cfg["color"]))
        lines.append("↔️ %s · ↕️ %s · 📐 max %d px"
                     % (ALIGN_UZ[cfg["align"]], VALIGN_UZ[cfg["valign"]], cfg["max_width"]))
        if el != "name":
            lines.append("📝 <code>%s</code>" % utils.esc(cfg.get("text") or ""))
    else:
        lines.append("🔳 O'lcham: %d px · %s" % (cfg["size"], cfg["color"]))
    lines.append("")
    if s["grid"]:
        lines.append("🔲 To'r yoqilgan — katak kodini yozing: <code>F7</code>")
    lines.append("⌨️ Koordinatani to'g'ridan-to'g'ri yozish: <code>1200 800</code>")
    return "\n".join(lines)


# ---------------- preview ----------------
async def make_preview(el, uid):
    s = sess(uid)
    d = sample_data()

    def _work():
        img = render.render(d["name"], d["no"], utils.qr_payload(d["no"]),
                            highlight=el, grid=s["grid"], preview=True)
        return render.to_jpeg_bytes(img, 82)
    return await asyncio.to_thread(_work)


async def show_editor(target, el, uid, bot: Bot = None):
    """target: Message (edit qilinadi) yoki chat_id."""
    sess(uid)["el"] = el
    photo = await make_preview(el, uid)
    file = BufferedInputFile(photo, filename="preview.jpg")
    markup = editor_kb(el, uid)
    cap = caption(el, uid)
    if isinstance(target, Message) and target.photo:
        try:
            await target.edit_media(
                InputMediaPhoto(media=file, caption=cap, parse_mode="HTML"),
                reply_markup=markup)
            return target
        except Exception:
            pass
    chat_id = target.chat.id if isinstance(target, Message) else target
    if isinstance(target, Message):
        try:
            await target.delete()
        except Exception:
            pass
    b = bot or (target.bot if isinstance(target, Message) else None)
    return await b.send_photo(chat_id, file, caption=cap, parse_mode="HTML",
                              reply_markup=markup)


def save(el, cfg):
    db.save_layout(el, cfg)


# ---------------- handlerlar ----------------
@router.callback_query(F.data == "ed:nop")
async def nop(call: CallbackQuery):
    await call.answer()


@router.callback_query(F.data == "ed:menu")
async def menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    sess(call.from_user.id)["el"] = None
    text = ("🎯 <b>Joylashuv editori</b>\n\n"
            "Elementni tanlang va strelkalar bilan kerakli joyga suring.\n"
            "Har bosishda natija darhol ko'rinadi.")
    if call.message.photo:
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer(text, reply_markup=elements_kb())
    else:
        await call.message.edit_text(text, reply_markup=elements_kb())
    await call.answer()


@router.callback_query(F.data.startswith("ed:el:"))
async def open_el(call: CallbackQuery):
    el = call.data.split(":")[2]
    await call.answer()
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:mv:"))
async def move(call: CallbackQuery):
    _, _, el, dx, dy = call.data.split(":")
    s = sess(call.from_user.id)
    cfg = render.get_cfg(el, *tpl_size())
    w, h = tpl_size()
    cfg["x"] = max(0, min(w, cfg["x"] + int(dx) * s["step"]))
    cfg["y"] = max(0, min(h, cfg["y"] + int(dy) * s["step"]))
    save(el, cfg)
    await call.answer("X:%d Y:%d" % (cfg["x"], cfg["y"]))
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:step:"))
async def step(call: CallbackQuery):
    el = call.data.split(":")[2]
    s = sess(call.from_user.id)
    s["step"] = STEPS[(STEPS.index(s["step"]) + 1) % len(STEPS)] if s["step"] in STEPS else 25
    await call.answer("Qadam: %d px" % s["step"])
    try:
        await call.message.edit_reply_markup(reply_markup=editor_kb(el, call.from_user.id))
    except Exception:
        pass


@router.callback_query(F.data.startswith("ed:center:"))
async def center(call: CallbackQuery):
    el = call.data.split(":")[2]
    w, h = tpl_size()
    cfg = render.get_cfg(el, w, h)
    cfg["x"] = w // 2
    save(el, cfg)
    await call.answer("Gorizontal markazga qo'yildi")
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:size:"))
async def size(call: CallbackQuery):
    _, _, el, d = call.data.split(":")
    d = int(d)
    cfg = render.get_cfg(el, *tpl_size())
    s = sess(call.from_user.id)
    delta = max(1, s["step"] // 5) if s["step"] > 5 else 2
    if el in render.TEXT_ELEMENTS:
        cfg["font_size"] = max(8, min(600, cfg["font_size"] + d * delta))
    else:
        cfg["size"] = max(40, min(2000, cfg["size"] + d * delta * 2))
    save(el, cfg)
    await call.answer()
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:mw:"))
async def maxwidth(call: CallbackQuery):
    _, _, el, d = call.data.split(":")
    cfg = render.get_cfg(el, *tpl_size())
    w, _h = tpl_size()
    cfg["max_width"] = max(0, min(w, cfg["max_width"] + int(d) * 50))
    save(el, cfg)
    await call.answer("Maksimal kenglik: %d" % cfg["max_width"])
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:angle:"))
async def angle(call: CallbackQuery):
    _, _, el, d = call.data.split(":")
    cfg = render.get_cfg(el, *tpl_size())
    cfg["angle"] = (int(cfg.get("angle", 0)) + int(d) * 5) % 360
    save(el, cfg)
    await call.answer("Burchak: %d°" % cfg["angle"])
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:align:"))
async def align(call: CallbackQuery):
    el = call.data.split(":")[2]
    cfg = render.get_cfg(el, *tpl_size())
    cfg["align"] = ALIGNS[(ALIGNS.index(cfg["align"]) + 1) % 3]
    save(el, cfg)
    await call.answer(ALIGN_UZ[cfg["align"]])
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:valign:"))
async def valign(call: CallbackQuery):
    el = call.data.split(":")[2]
    cfg = render.get_cfg(el, *tpl_size())
    cfg["valign"] = VALIGNS[(VALIGNS.index(cfg["valign"]) + 1) % 3]
    save(el, cfg)
    await call.answer(VALIGN_UZ[cfg["valign"]])
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:upper:"))
async def upper(call: CallbackQuery):
    el = call.data.split(":")[2]
    cfg = render.get_cfg(el, *tpl_size())
    cfg["upper"] = not cfg.get("upper")
    save(el, cfg)
    await call.answer("KATTA HARF" if cfg["upper"] else "Oddiy")
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:on:"))
async def toggle(call: CallbackQuery):
    el = call.data.split(":")[2]
    cfg = render.get_cfg(el, *tpl_size())
    cfg["enabled"] = not cfg.get("enabled")
    save(el, cfg)
    await call.answer("Yoqildi" if cfg["enabled"] else "O'chirildi")
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:grid:"))
async def grid(call: CallbackQuery):
    el = call.data.split(":")[2]
    s = sess(call.from_user.id)
    s["grid"] = not s["grid"]
    await call.answer("To'r yoqildi" if s["grid"] else "To'r o'chirildi")
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data.startswith("ed:reset:"))
async def reset_el(call: CallbackQuery):
    el = call.data.split(":")[2]
    save(el, render.default_cfg(el, *tpl_size()))
    await call.answer("Tiklandi")
    await show_editor(call.message, el, call.from_user.id, call.bot)


@router.callback_query(F.data == "ed:resetall")
async def reset_all(call: CallbackQuery, state: FSMContext):
    db.reset_layout()
    await call.answer("Barcha joylashuvlar tiklandi", show_alert=True)
    await menu(call, state)


# ---------- rang ----------
@router.callback_query(F.data.startswith("ed:color:"))
async def color_menu(call: CallbackQuery):
    el = call.data.split(":")[2]
    rows, row = [], []
    for title, hexv in COLORS:
        row.append(InlineKeyboardButton(text=title,
                                        callback_data="ed:sc:%s:%s" % (el, hexv.lstrip("#"))))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⌨️ HEX kiritish", callback_data="ed:hex:%s" % el)])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="ed:el:%s" % el)])
    await call.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()


@router.callback_query(F.data.startswith("ed:sc:"))
async def set_color(call: CallbackQuery):
    _, _, el, hexv = call.data.split(":")
    cfg = render.get_cfg(el, *tpl_size())
    cfg["color"] = "#" + hexv
    save(el, cfg)
    await call.answer(cfg["color"])
    await show_editor(call.message, el, call.from_user.id, call.bot)


# ---------- shrift ----------
@router.callback_query(F.data.startswith("ed:font:"))
async def font_menu(call: CallbackQuery):
    el = call.data.split(":")[2]
    fonts = render.list_fonts()
    rows = [[InlineKeyboardButton(text=f, callback_data="ed:sf:%s:%d" % (el, i))]
            for i, f in enumerate(fonts[:20])]
    rows.append([InlineKeyboardButton(text="📤 Yangi shrift yuklash", callback_data="a:tpl:font")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="ed:el:%s" % el)])
    await call.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()


@router.callback_query(F.data.startswith("ed:sf:"))
async def set_font(call: CallbackQuery):
    _, _, el, idx = call.data.split(":")
    fonts = render.list_fonts()
    i = int(idx)
    if i < len(fonts):
        cfg = render.get_cfg(el, *tpl_size())
        cfg["font"] = fonts[i]
        save(el, cfg)
    await call.answer()
    await show_editor(call.message, el, call.from_user.id, call.bot)


# ---------- matn / koordinata / hex (FSM) ----------
@router.callback_query(F.data.startswith("ed:xy:"))
async def ask_xy(call: CallbackQuery):
    el = call.data.split(":")[2]
    w, h = tpl_size()
    await call.answer(
        "Chatga yozing: X va Y (0-%d, 0-%d). Masalan: 1200 800" % (w, h), show_alert=True)


@router.callback_query(F.data.startswith("ed:text:"))
async def ask_text(call: CallbackQuery, state: FSMContext):
    el = call.data.split(":")[2]
    await state.set_state(EdText.value)
    await state.update_data(el=el)
    await call.message.answer(
        "📝 <b>%s</b> uchun matn shablonini yuboring.\n\n"
        "O'rin egallovchilar: <code>{name}</code> <code>{no}</code> "
        "<code>{date}</code> <code>{year}</code>\n"
        "Masalan: <code>№ {no}</code>" % render.ELEMENT_TITLES[el])
    await call.answer()


@router.message(EdText.value, F.text)
async def save_text(message: Message, state: FSMContext):
    data = await state.get_data()
    el = data.get("el")
    await state.clear()
    cfg = render.get_cfg(el, *tpl_size())
    cfg["text"] = message.text.strip()
    cfg["enabled"] = True
    save(el, cfg)
    await message.answer("✅ Saqlandi")
    await show_editor(message.chat.id, el, message.from_user.id, message.bot)


@router.callback_query(F.data.startswith("ed:hex:"))
async def ask_hex(call: CallbackQuery, state: FSMContext):
    el = call.data.split(":")[2]
    await state.set_state(EdText.color)
    await state.update_data(el=el)
    await call.message.answer("🎨 HEX rangni yuboring. Masalan: <code>#C8A44D</code>")
    await call.answer()


@router.message(EdText.color, F.text)
async def save_hex(message: Message, state: FSMContext):
    data = await state.get_data()
    el = data.get("el")
    await state.clear()
    cfg = render.get_cfg(el, *tpl_size())
    cfg["color"] = message.text.strip()
    save(el, cfg)
    await show_editor(message.chat.id, el, message.from_user.id, message.bot)


# ---------- test sertifikat ----------
@router.callback_query(F.data == "ed:test")
async def test_cert(call: CallbackQuery):
    await call.answer("Tayyorlanmoqda...")
    d = sample_data()
    png, pdf = await utils.build_certificate(d["name"], d["no"])
    await call.message.answer_document(
        BufferedInputFile(png, filename="test.png"),
        caption="🧪 Test sertifikat (to'liq o'lcham)")
    if pdf:
        await call.message.answer_document(BufferedInputFile(pdf, filename="test.pdf"))


# ---------- chatdan koordinata qabul qilish ----------
_xy_re = re.compile(r"^\s*(\d{1,5})\s*[ ,;xX]\s*(\d{1,5})\s*$")
_cell_re = re.compile(r"^\s*([A-Za-z])\s*(\d{1,2})\s*$")


@router.message(F.text.regexp(r"^\s*(?:\d{1,5}\s*[ ,;xX]\s*\d{1,5}|[A-Za-z]\s*\d{1,2})\s*$"))
async def quick_coords(message: Message, state: FSMContext):
    """Editor ochiq bo'lsa: '1200 800' yoki 'F7' yozib joylashtirish."""
    if not utils.is_admin(message.from_user.id):
        return
    if await state.get_state() is not None:
        return
    s = SESSIONS.get(message.from_user.id)
    if not s or not s.get("el"):
        return
    el = s["el"]
    w, h = tpl_size()
    m = _xy_re.match(message.text)
    if m:
        x, y = int(m.group(1)), int(m.group(2))
    else:
        m = _cell_re.match(message.text)
        if not m:
            return
        pos = render.grid_cell_center(w, h, m.group(1), m.group(2))
        if not pos:
            await message.answer("❗️ Bunday katak yo'q.")
            return
        x, y = pos
    cfg = render.get_cfg(el, w, h)
    cfg["x"], cfg["y"] = max(0, min(w, x)), max(0, min(h, y))
    save(el, cfg)
    try:
        await message.delete()
    except Exception:
        pass
    await show_editor(message.chat.id, el, message.from_user.id, message.bot)
