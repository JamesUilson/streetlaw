# -*- coding: utf-8 -*-
import asyncio
import html
import os
import re

from aiogram import Bot
from aiogram.types import BufferedInputFile, InputMediaDocument

import db
import render
import texts
from config import ADMINS

BOT_USERNAME = {"value": ""}

_name_re = re.compile(r"^[A-Za-zÀ-ÿА-Яа-яЎўҚқҒғҲҳЁё'’`\-\. ]+$")


def is_admin(user_id) -> bool:
    return int(user_id) in ADMINS


def esc(s):
    return html.escape(str(s or ""))


def validate_name(text):
    """(ok, natija_yoki_xato_matni)"""
    name = " ".join((text or "").split())
    if len(name) < 5:
        return False, texts.NAME_TOO_SHORT
    if len(name) > 60:
        return False, texts.NAME_TOO_LONG
    if not _name_re.match(name) or len(name.split()) < 2:
        return False, texts.NAME_BAD
    # Har bir so'zning bosh harfini katta qilish
    name = " ".join(w[0].upper() + w[1:] if w else w for w in name.split())
    return True, name


def has_template() -> bool:
    p = db.get_setting("template_path", "")
    return bool(p) and os.path.exists(p)


def qr_payload(cert_no) -> str:
    u = BOT_USERNAME.get("value")
    if u:
        return "https://t.me/%s?start=%s" % (u, cert_no)
    return cert_no


async def check_subscription(bot: Bot, user_id):
    """A'zo bo'lmagan kanallar ro'yxatini qaytaradi."""
    if not db.get_bool("require_sub"):
        return []
    missing = []
    for ch in db.list_channels():
        try:
            m = await bot.get_chat_member(ch["chat_id"], user_id)
            if m.status in ("left", "kicked"):
                missing.append(ch)
        except Exception as e:
            print("[sub] %s tekshirib bo'lmadi: %s" % (ch["chat_id"], e))
    return missing


async def build_certificate(full_name, cert_no, issued_at=None):
    """Og'ir ishni alohida oqimda bajaradi — bot bloklanmaydi."""
    def _work():
        img = render.render(full_name, cert_no, qr_payload(cert_no), issued_at)
        png = render.to_png_bytes(img)
        pdf = render.to_pdf_bytes(img) if db.get_bool("make_pdf") else None
        return png, pdf
    return await asyncio.to_thread(_work)


async def send_certificate(bot: Bot, chat_id, cert_row):
    """Sertifikatni yuboradi. file_id bo'lsa qayta chizmaydi (server yuki kam)."""
    cert_no = cert_row["cert_no"]
    caption = texts.CERT_CAPTION.format(
        name=esc(cert_row["full_name"]), no=cert_no,
        date=render.local_date(cert_row["issued_at"]),
    )
    if cert_row["png_file_id"]:
        media = [InputMediaDocument(media=cert_row["png_file_id"], caption=caption,
                                    parse_mode="HTML")]
        if cert_row["pdf_file_id"]:
            media.append(InputMediaDocument(media=cert_row["pdf_file_id"]))
        try:
            await bot.send_media_group(chat_id, media=media)
            return
        except Exception as e:
            print("[cert] file_id bilan yuborilmadi, qayta chiziladi: %s" % e)

    png, pdf = await build_certificate(cert_row["full_name"], cert_no, cert_row["issued_at"])
    safe = cert_no.replace("/", "-")
    media = [InputMediaDocument(
        media=BufferedInputFile(png, filename="sertifikat-%s.png" % safe),
        caption=caption, parse_mode="HTML")]
    if pdf:
        media.append(InputMediaDocument(
            media=BufferedInputFile(pdf, filename="sertifikat-%s.pdf" % safe)))
    msgs = await bot.send_media_group(chat_id, media=media)
    try:
        png_id = msgs[0].document.file_id
        pdf_id = msgs[1].document.file_id if len(msgs) > 1 else None
        db.save_cert_files(cert_no, png_id, pdf_id)
    except Exception:
        pass


async def notify_admins(bot: Bot, text, reply_markup=None):
    for aid in ADMINS:
        try:
            await bot.send_message(aid, text, reply_markup=reply_markup)
        except Exception:
            pass
        await asyncio.sleep(0.05)
