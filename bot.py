# -*- coding: utf-8 -*-
"""Sertifikat boti — ishga tushirish nuqtasi.

Ishga tushirish:  python bot.py
"""
import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, CallbackQuery, Message

import admin_handlers
import db
import editor
import keyboards as kb
import texts
import user_handlers
import utils
from config import ADMINS, BOT_TOKEN

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("certbot")

fallback = Router()


@fallback.message(F.text)
async def unknown(message: Message):
    await message.answer(
        "Quyidagi tugmalardan foydalaning 👇",
        reply_markup=kb.main_menu(utils.is_admin(message.from_user.id)))


@fallback.callback_query()
async def old_button(call: CallbackQuery):
    await call.answer("Bu tugma eskirgan. /start bosing.", show_alert=True)


async def on_startup(bot: Bot):
    me = await bot.get_me()
    utils.BOT_USERNAME["value"] = me.username
    await bot.set_my_commands([
        BotCommand(command="start", description="Boshlash"),
        BotCommand(command="id", description="Mening ID raqamim"),
    ])
    log.info("Bot ishga tushdi: @%s | adminlar: %s", me.username, ADMINS)
    for aid in ADMINS:
        try:
            await bot.send_message(aid, "✅ Bot ishga tushdi.",
                                   reply_markup=kb.main_menu(True))
        except Exception:
            pass


def is_admin_cb(event) -> bool:
    return utils.is_admin(event.from_user.id)


async def main():
    db.init()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    # Admin bo'limlariga faqat adminlar kira oladi
    admin_handlers.router.callback_query.filter(is_admin_cb)
    editor.router.callback_query.filter(is_admin_cb)
    editor.router.message.filter(is_admin_cb)

    dp.include_router(user_handlers.router)
    dp.include_router(admin_handlers.router)
    dp.include_router(editor.router)
    dp.include_router(fallback)

    dp.startup.register(on_startup)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=["message", "callback_query",
                                                 "my_chat_member"])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("To'xtatildi.")
