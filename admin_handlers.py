# -*- coding: utf-8 -*-
"""Admin panel — hammasi bot ichida."""
import asyncio
import csv
import io
import os
import time

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (BufferedInputFile, CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message)
from PIL import Image

import db
import keyboards as kb
import render
import texts
import utils
from config import FONTS_DIR, TEMPLATES_DIR, TZ_OFFSET

router = Router()
MAX_TPL_SIDE = 4000  # undan kattasi kichraytiriladi (server yengil bo'lishi uchun)


class Adm(StatesGroup):
    tpl = State()
    font = State()
    channel = State()
    answer = State()
    broadcast = State()
    setting = State()


def _admin_only(uid):
    return utils.is_admin(uid)


async def show_menu(target, edit=False):
    n = db.count_questions("new")
    text = "🛠 <b>Admin panel</b>\n\nKerakli bo'limni tanlang."
    if edit and isinstance(target, Message):
        try:
            await target.edit_text(text, reply_markup=kb.admin_menu(n))
            return
        except Exception:
            pass
    if isinstance(target, Message):
        await target.answer(text, reply_markup=kb.admin_menu(n))


@router.message(Command("admin"))
@router.message(F.text == texts.BTN_ADMIN)
async def admin_entry(message: Message, state: FSMContext):
    if not _admin_only(message.from_user.id):
        await message.answer(texts.NOT_ADMIN)
        return
    await state.clear()
    await show_menu(message)


@router.callback_query(F.data == "a:menu")
async def cb_menu(call: CallbackQuery, state: FSMContext):
    if not _admin_only(call.from_user.id):
        await call.answer(texts.NOT_ADMIN, show_alert=True)
        return
    await state.clear()
    if call.message.photo:
        try:
            await call.message.delete()
        except Exception:
            pass
        await show_menu(call.message)
    else:
        await show_menu(call.message, edit=True)
    await call.answer()


# ---------------- statistika ----------------
@router.callback_query(F.data == "a:stats")
async def cb_stats(call: CallbackQuery):
    s = db.stats()
    text = (
        "📊 <b>Statistika</b>\n\n"
        "👥 Foydalanuvchilar: <b>%(users)d</b>\n"
        "   • bugun: %(users_day)d\n"
        "   • 7 kunda: %(users_week)d\n"
        "   • botni bloklagan: %(blocked)d\n\n"
        "🎓 Berilgan sertifikatlar: <b>%(certs)d</b>\n"
        "   • bugun: %(certs_day)d\n"
        "   • 7 kunda: %(certs_week)d\n\n"
        "💬 Savollar: %(q_all)d (yangi: %(q_new)d)" % s
    )
    await call.message.edit_text(text, reply_markup=kb.back_kb())
    await call.answer()


# ---------------- shablon ----------------
@router.callback_query(F.data == "a:tpl")
async def cb_tpl(call: CallbackQuery, state: FSMContext):
    await state.clear()
    path = db.get_setting("template_path", "")
    if path and os.path.exists(path):
        info = "✅ Shablon yuklangan\n📐 O'lcham: %s x %s px\n📄 %s" % (
            db.get_setting("template_w"), db.get_setting("template_h"),
            os.path.basename(path))
    else:
        info = "⚠️ Shablon yuklanmagan"
    await call.message.edit_text(
        "🖼 <b>Sertifikat shabloni</b>\n\n%s\n\n"
        "Yangi shablon yuklaganingizda elementlar joylashuvi avtomatik "
        "moslashtiriladi." % info,
        reply_markup=kb.tpl_kb(bool(path)))
    await call.answer()


@router.callback_query(F.data == "a:tpl:up")
async def cb_tpl_up(call: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.tpl)
    await call.message.answer(
        "📤 Shablonni <b>rasm</b> yoki <b>fayl</b> sifatida yuboring (PNG/JPG).\n\n"
        "💡 Sifat yo'qolmasligi uchun <b>fayl (document)</b> ko'rinishida yuborish tavsiya etiladi.")
    await call.answer()


@router.message(Adm.tpl, F.photo | F.document)
async def tpl_receive(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    if message.photo:
        file_id = message.photo[-1].file_id
    else:
        if not (message.document.mime_type or "").startswith("image/"):
            await message.answer("❗️ Bu rasm emas. PNG yoki JPG yuboring.")
            return
        file_id = message.document.file_id
    msg = await message.answer("⏳ Yuklanmoqda...")
    buf = io.BytesIO()
    await bot.download(file_id, destination=buf)
    buf.seek(0)
    try:
        img = Image.open(buf).convert("RGB")
    except Exception:
        await msg.edit_text("❗️ Rasmni ocholmadim. Boshqa fayl yuboring.")
        return
    if max(img.size) > MAX_TPL_SIDE:
        r = MAX_TPL_SIDE / max(img.size)
        img = img.resize((int(img.width * r), int(img.height * r)), Image.LANCZOS)

    old_w = int(db.get_setting("template_w", "0") or 0)
    old_h = int(db.get_setting("template_h", "0") or 0)
    path = os.path.join(TEMPLATES_DIR, "tpl_%d.png" % int(time.time()))
    img.save(path, "PNG", optimize=True)

    # eski shablonlarni tozalash (disk band qilmasin)
    old_path = db.get_setting("template_path", "")
    if old_path and os.path.exists(old_path) and old_path != path:
        try:
            os.remove(old_path)
        except OSError:
            pass

    db.set_setting("template_path", path)
    db.set_setting("template_w", img.width)
    db.set_setting("template_h", img.height)
    db.clear_cert_files()

    scaled = False
    if old_w and old_h and (old_w != img.width or old_h != img.height):
        rx, ry = img.width / old_w, img.height / old_h
        for el, cfg in db.all_layout().items():
            cfg["x"] = int(cfg.get("x", 0) * rx)
            cfg["y"] = int(cfg.get("y", 0) * ry)
            cfg["font_size"] = max(8, int(cfg.get("font_size", 40) * ry))
            cfg["size"] = max(40, int(cfg.get("size", 300) * ry))
            cfg["max_width"] = int(cfg.get("max_width", 0) * rx)
            db.save_layout(el, cfg)
        scaled = True

    await msg.edit_text(
        "✅ Shablon saqlandi (%dx%d px).%s\n\n"
        "Endi «🎯 Joylashuvni tahrirlash» orqali ism, raqam va QR joyini sozlang."
        % (img.width, img.height, "\n🔄 Joylashuvlar yangi o'lchamga moslashtirildi."
           if scaled else ""))
    await show_menu(message)


@router.callback_query(F.data == "a:tpl:prev")
async def cb_tpl_prev(call: CallbackQuery):
    await call.answer("Tayyorlanmoqda...")
    d = {"name": "Baxtiyor Baxodirov", "no": db.next_cert_no()}
    png, pdf = await utils.build_certificate(d["name"], d["no"])
    await call.message.answer_document(BufferedInputFile(png, filename="namuna.png"),
                                       caption="👁 Namuna")
    if pdf:
        await call.message.answer_document(BufferedInputFile(pdf, filename="namuna.pdf"))


@router.callback_query(F.data == "a:tpl:font")
async def cb_font(call: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.font)
    await call.message.answer(
        "🔤 <b>.ttf</b> yoki <b>.otf</b> shrift faylini yuboring.\n\n"
        "Mavjud shriftlar:\n" + "\n".join("• " + f for f in render.list_fonts()))
    await call.answer()


@router.message(Adm.font, F.document)
async def font_receive(message: Message, state: FSMContext, bot: Bot):
    name = message.document.file_name or ""
    if not name.lower().endswith((".ttf", ".otf")):
        await message.answer("❗️ Faqat .ttf yoki .otf fayl.")
        return
    await state.clear()
    dest = os.path.join(FONTS_DIR, os.path.basename(name))
    await bot.download(message.document.file_id, destination=dest)
    await message.answer("✅ Shrift qo'shildi: <code>%s</code>" % utils.esc(name))
    await show_menu(message)


# ---------------- kanallar ----------------
@router.callback_query(F.data == "a:ch")
async def cb_ch(call: CallbackQuery, state: FSMContext):
    await state.clear()
    chs = db.list_channels()
    text = "📢 <b>Majburiy kanallar</b>\n\n"
    if chs:
        text += "\n".join("• %s (<code>%s</code>)" % (utils.esc(c["title"]), c["chat_id"])
                          for c in chs)
        text += "\n\nO'chirish uchun kanal nomini bosing."
    else:
        text += "Hozircha kanal qo'shilmagan."
    text += "\n\n⚠️ Bot kanalda <b>admin</b> bo'lishi shart."
    await call.message.edit_text(text, reply_markup=kb.channels_kb(chs))
    await call.answer()


@router.callback_query(F.data.startswith("a:ch:del:"))
async def cb_ch_del(call: CallbackQuery, state: FSMContext):
    db.del_channel(int(call.data.split(":")[3]))
    await call.answer("O'chirildi")
    await cb_ch(call, state)


@router.callback_query(F.data == "a:ch:add")
async def cb_ch_add(call: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.channel)
    await call.message.answer(
        "➕ Kanalni qo'shish uchun quyidagilardan birini yuboring:\n\n"
        "1️⃣ Kanaldan istalgan postni <b>forward</b> qiling\n"
        "2️⃣ Kanal username: <code>@kanalim</code>\n"
        "3️⃣ Kanal ID: <code>-1001234567890</code>\n\n"
        "⚠️ Avval botni kanalga admin qiling!")
    await call.answer()


@router.message(Adm.channel)
async def ch_receive(message: Message, state: FSMContext, bot: Bot):
    target = None
    if message.forward_from_chat:
        target = message.forward_from_chat.id
    elif message.text:
        t = message.text.strip()
        target = int(t) if t.lstrip("-").isdigit() else t
    if target is None:
        await message.answer("❗️ Tushunarsiz. Forward qiling yoki @username yuboring.")
        return
    try:
        chat = await bot.get_chat(target)
        me = await bot.get_me()
        member = await bot.get_chat_member(chat.id, me.id)
        if member.status not in ("administrator", "creator"):
            await message.answer("❗️ Bot bu kanalda admin emas. Avval admin qiling.")
            return
        link = chat.invite_link
        if not link and not chat.username:
            try:
                link = await bot.export_chat_invite_link(chat.id)
            except Exception:
                link = None
    except Exception as e:
        await message.answer("❗️ Kanalni topolmadim: <code>%s</code>" % utils.esc(e))
        return
    await state.clear()
    db.add_channel(chat.id, chat.title or "Kanal", chat.username, link)
    await message.answer("✅ Qo'shildi: <b>%s</b>" % utils.esc(chat.title))
    await show_menu(message)


# ---------------- savollar ----------------
@router.callback_query(F.data.startswith("a:q:"))
async def cb_questions(call: CallbackQuery, state: FSMContext):
    await state.clear()
    _, _, status, page = call.data.split(":")
    page = int(page)
    st = None if status == "all" else status
    items = db.list_questions(st, limit=8, offset=page * 8)
    total = db.count_questions(st)
    title = "🆕 Yangi savollar" if st == "new" else "📋 Barcha savollar"
    text = "%s (%d ta)" % (title, total)
    if not items:
        text += "\n\nHozircha savol yo'q."
    await call.message.edit_text(text, reply_markup=kb.questions_kb(items, status, page, total))
    await call.answer()


@router.callback_query(F.data.startswith("a:qv:"))
async def cb_qview(call: CallbackQuery):
    qid = int(call.data.split(":")[2])
    q = db.get_question(qid)
    if not q:
        await call.answer("Topilmadi", show_alert=True)
        return
    u = db.get_user(q["user_id"])
    when = time.strftime("%d.%m.%Y %H:%M", time.gmtime(q["created_at"] + TZ_OFFSET * 3600))
    text = ("💬 <b>Savol #%d</b>\n👤 %s (@%s)\n🆔 <code>%d</code>\n🕒 %s\n\n%s"
            % (qid, utils.esc(u["full_name"] or u["tg_name"] if u else "-"),
               (u["username"] if u else None) or "-", q["user_id"], when,
               utils.esc(q["text"])))
    if q["answer"]:
        text += "\n\n✅ <b>Javob:</b>\n%s" % utils.esc(q["answer"])
    await call.message.edit_text(text, reply_markup=kb.question_view_kb(qid, q["status"]))
    await call.answer()


@router.callback_query(F.data.startswith("a:qc:"))
async def cb_qclose(call: CallbackQuery, state: FSMContext):
    qid = int(call.data.split(":")[2])
    db.mark_question(qid, "closed")
    await call.answer("Arxivlandi")
    call.data = "a:q:new:0"
    await cb_questions(call, state)


@router.callback_query(F.data.startswith("a:qa:"))
async def cb_qanswer(call: CallbackQuery, state: FSMContext):
    qid = int(call.data.split(":")[2])
    await state.set_state(Adm.answer)
    await state.update_data(qid=qid)
    q = db.get_question(qid)
    await call.message.answer(
        "✍️ <b>#%d</b> savolga javobni yozing:\n\n<i>%s</i>" % (qid, utils.esc(q["text"])))
    await call.answer()


@router.message(Adm.answer, F.text)
async def qanswer_send(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    qid = data.get("qid")
    await state.clear()
    q = db.get_question(qid)
    if not q:
        await message.answer("Savol topilmadi.")
        return
    db.answer_question(qid, message.text, message.from_user.id)
    try:
        await bot.send_message(
            q["user_id"],
            texts.ANSWER_TO_USER.format(q=utils.esc(q["text"]), a=utils.esc(message.text)))
        await message.answer("✅ Javob yuborildi.")
    except Exception as e:
        await message.answer("⚠️ Javob saqlandi, lekin yuborilmadi: %s" % utils.esc(e))
    await show_menu(message)


# ---------------- foydalanuvchilar ----------------
@router.callback_query(F.data == "a:users")
async def cb_users(call: CallbackQuery):
    await call.answer("Tayyorlanmoqda...")
    rows = db.export_users_rows()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["user_id", "username", "ism_familiya", "royxatdan_otgan", "sertifikat_raqami"])
    for r in rows:
        w.writerow([r["user_id"], r["username"] or "", r["full_name"] or "",
                    time.strftime("%d.%m.%Y %H:%M",
                                  time.gmtime((r["created_at"] or 0) + TZ_OFFSET * 3600)),
                    r["cert_no"] or ""])
    data = ("﻿" + out.getvalue()).encode("utf-8")
    await call.message.answer_document(
        BufferedInputFile(data, filename="foydalanuvchilar.csv"),
        caption="👥 Jami: %d ta" % len(rows))


# ---------------- broadcast ----------------
@router.callback_query(F.data == "a:bc")
async def cb_bc(call: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.broadcast)
    await call.message.answer(
        "📨 Yubormoqchi bo'lgan xabaringizni jo'nating (matn, rasm, video — farqi yo'q).\n"
        "Bekor qilish: /admin")
    await call.answer()


@router.message(Adm.broadcast)
async def bc_send(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    users = db.all_user_ids()
    status = await message.answer("📨 Yuborilmoqda... 0/%d" % len(users))
    ok = fail = 0
    for i, uid in enumerate(users, 1):
        try:
            await bot.copy_message(uid, message.chat.id, message.message_id)
            ok += 1
        except Exception:
            fail += 1
            db.set_blocked(uid, 1)
        await asyncio.sleep(0.05)
        if i % 25 == 0:
            try:
                await status.edit_text("📨 Yuborilmoqda... %d/%d" % (i, len(users)))
            except Exception:
                pass
    await status.edit_text("✅ Tugadi.\n\n📬 Yetkazildi: %d\n🚫 Yetkazilmadi: %d" % (ok, fail))


# ---------------- sozlamalar ----------------
def _settings_state():
    return {k: db.get_bool(k) for k in
            ("registration_open", "require_sub", "one_per_user", "make_pdf")}


@router.callback_query(F.data == "a:set")
async def cb_set(call: CallbackQuery, state: FSMContext):
    await state.clear()
    text = ("⚙️ <b>Sozlamalar</b>\n\n"
            "🔢 Prefiks: <code>%s</code>\n"
            "#️⃣ Boshlang'ich raqam: <code>%s</code>\n"
            "📅 Sana formati: <code>%s</code>"
            % (db.get_setting("cert_prefix"), db.get_setting("cert_start"),
               db.get_setting("date_format")))
    await call.message.edit_text(text, reply_markup=kb.settings_kb(_settings_state()))
    await call.answer()


@router.callback_query(F.data.startswith("a:set:t:"))
async def cb_set_toggle(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":")[3]
    db.set_setting(key, "0" if db.get_bool(key) else "1")
    await call.answer("O'zgartirildi")
    await cb_set(call, state)


@router.callback_query(F.data.startswith("a:set:e:"))
async def cb_set_edit(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":")[3]
    await state.set_state(Adm.setting)
    await state.update_data(key=key)
    await call.message.answer(
        "✏️ Yangi qiymatni yuboring.\n\nHozirgi qiymat:\n<code>%s</code>"
        % utils.esc(db.get_setting(key)))
    await call.answer()


@router.message(Adm.setting, F.text)
async def set_save(message: Message, state: FSMContext):
    data = await state.get_data()
    key = data.get("key")
    await state.clear()
    db.set_setting(key, message.text)
    await message.answer("✅ Saqlandi.")
    await show_menu(message)
