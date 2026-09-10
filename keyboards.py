# -*- coding: utf-8 -*-
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove)

import texts

RM = ReplyKeyboardRemove()


def main_menu(is_admin=False):
    rows = [
        [KeyboardButton(text=texts.BTN_GET_CERT)],
        [KeyboardButton(text=texts.BTN_MY_CERT), KeyboardButton(text=texts.BTN_ASK)],
        [KeyboardButton(text=texts.BTN_ABOUT)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=texts.BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=texts.BTN_CANCEL)]], resize_keyboard=True
    )


def confirm_name_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ To'g'ri", callback_data="name:ok"),
        InlineKeyboardButton(text="✏️ Qayta yozish", callback_data="name:retry"),
    ]])


def subs_kb(channels):
    rows = []
    for ch in channels:
        url = ch["invite_link"] or (
            "https://t.me/%s" % ch["username"] if ch["username"] else None
        )
        if url:
            rows.append([InlineKeyboardButton(text="📢 %s" % (ch["title"] or "Kanal"), url=url)])
    rows.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="sub:check")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------------- ADMIN ----------------
def admin_menu(q_new=0):
    q_text = "💬 Savollar" + (" (%d)" % q_new if q_new else "")
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistika", callback_data="a:stats"),
         InlineKeyboardButton(text="🖼 Shablon", callback_data="a:tpl")],
        [InlineKeyboardButton(text="🎯 Joylashuvni tahrirlash", callback_data="ed:menu")],
        [InlineKeyboardButton(text="📢 Majburiy kanallar", callback_data="a:ch"),
         InlineKeyboardButton(text=q_text, callback_data="a:q:new:0")],
        [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="a:users"),
         InlineKeyboardButton(text="📨 Xabar yuborish", callback_data="a:bc")],
        [InlineKeyboardButton(text="⚙️ Sozlamalar", callback_data="a:set")],
    ])


def back_kb(cb="a:menu", text="⬅️ Orqaga"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text, callback_data=cb)]
    ])


def tpl_kb(has_tpl):
    rows = [[InlineKeyboardButton(text="📤 Shablon yuklash", callback_data="a:tpl:up")]]
    if has_tpl:
        rows.append([InlineKeyboardButton(text="👁 Namunani ko'rish", callback_data="a:tpl:prev")])
    rows.append([InlineKeyboardButton(text="🔤 Shrift yuklash (.ttf)", callback_data="a:tpl:font")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="a:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def channels_kb(channels):
    rows = []
    for ch in channels:
        rows.append([InlineKeyboardButton(
            text="🗑 %s" % (ch["title"] or ch["chat_id"]),
            callback_data="a:ch:del:%s" % ch["chat_id"])])
    rows.append([InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="a:ch:add")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="a:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def questions_kb(items, status, page, total):
    rows = []
    for q in items:
        mark = "🆕" if q["status"] == "new" else ("✅" if q["status"] == "answered" else "📁")
        preview = (q["text"] or "")[:28].replace("\n", " ")
        rows.append([InlineKeyboardButton(
            text="%s #%d %s" % (mark, q["id"], preview),
            callback_data="a:qv:%d" % q["id"])])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data="a:q:%s:%d" % (status, page - 1)))
    if (page + 1) * 8 < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data="a:q:%s:%d" % (status, page + 1)))
    if nav:
        rows.append(nav)
    rows.append([
        InlineKeyboardButton(text="🆕 Yangi", callback_data="a:q:new:0"),
        InlineKeyboardButton(text="📋 Barchasi", callback_data="a:q:all:0"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="a:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def question_view_kb(qid, status):
    rows = [[InlineKeyboardButton(text="✍️ Javob berish", callback_data="a:qa:%d" % qid)]]
    if status == "new":
        rows.append([InlineKeyboardButton(text="📁 Arxivlash", callback_data="a:qc:%d" % qid)])
    rows.append([InlineKeyboardButton(text="⬅️ Savollar", callback_data="a:q:new:0")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_kb(s):
    def t(flag, on, off):
        return on if flag else off
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=t(s["registration_open"], "🟢 Ro'yxat: OCHIQ", "🔴 Ro'yxat: YOPIQ"),
            callback_data="a:set:t:registration_open")],
        [InlineKeyboardButton(
            text=t(s["require_sub"], "🟢 Majburiy obuna: YOQ", "⚪️ Majburiy obuna: O'CHIQ"),
            callback_data="a:set:t:require_sub")],
        [InlineKeyboardButton(
            text=t(s["one_per_user"], "🟢 1 kishi = 1 sertifikat", "⚪️ Cheksiz sertifikat"),
            callback_data="a:set:t:one_per_user")],
        [InlineKeyboardButton(
            text=t(s["make_pdf"], "🟢 PDF: YOQ", "⚪️ PDF: O'CHIQ"),
            callback_data="a:set:t:make_pdf")],
        [InlineKeyboardButton(text="🔢 Raqam prefiksi", callback_data="a:set:e:cert_prefix"),
         InlineKeyboardButton(text="#️⃣ Boshlang'ich raqam", callback_data="a:set:e:cert_start")],
        [InlineKeyboardButton(text="👋 Salomlashuv matni", callback_data="a:set:e:welcome_text")],
        [InlineKeyboardButton(text="🎉 Tabrik matni", callback_data="a:set:e:success_text"),
         InlineKeyboardButton(text="📅 Sana formati", callback_data="a:set:e:date_format")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="a:menu")],
    ])
