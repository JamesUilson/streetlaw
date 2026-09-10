# -*- coding: utf-8 -*-
"""Oddiy foydalanuvchi uchun handlerlar."""
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import db
import keyboards as kb
import render
import texts
import utils

router = Router()


class Reg(StatesGroup):
    name = State()
    confirm = State()


class Ask(StatesGroup):
    text = State()


# ---------------- /start ----------------
@router.message(CommandStart(deep_link=True))
async def start_deeplink(message: Message, command: CommandObject, state: FSMContext):
    await state.clear()
    payload = (command.args or "").strip()
    db.add_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    cert = db.get_cert_by_no(payload)
    if cert:
        await message.answer(
            texts.VERIFY_OK.format(
                name=utils.esc(cert["full_name"]), no=cert["cert_no"],
                date=render.local_date(cert["issued_at"])),
            reply_markup=kb.main_menu(utils.is_admin(message.from_user.id)))
        return
    if payload:
        await message.answer(texts.VERIFY_FAIL)
    await start(message, state)


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    db.add_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    await message.answer(
        db.get_setting("welcome_text"),
        reply_markup=kb.main_menu(utils.is_admin(message.from_user.id)))


@router.message(Command("id"))
async def cmd_id(message: Message):
    await message.answer("🆔 Sizning ID: <code>%d</code>" % message.from_user.id)


@router.message(F.text == texts.BTN_CANCEL)
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(texts.CANCELLED,
                         reply_markup=kb.main_menu(utils.is_admin(message.from_user.id)))


@router.message(F.text == texts.BTN_ABOUT)
async def about(message: Message):
    await message.answer(texts.ABOUT)


# ---------------- sertifikat olish ----------------
async def _guard(message: Message, bot: Bot) -> bool:
    if not db.get_bool("registration_open"):
        await message.answer(texts.REG_CLOSED)
        return False
    if not utils.has_template():
        await message.answer(texts.NO_TEMPLATE)
        return False
    missing = await utils.check_subscription(bot, message.from_user.id)
    if missing:
        await message.answer(texts.SUB_REQUIRED, reply_markup=kb.subs_kb(missing))
        return False
    return True


@router.message(F.text == texts.BTN_GET_CERT)
async def get_cert(message: Message, state: FSMContext, bot: Bot):
    if not await _guard(message, bot):
        return
    existing = db.get_cert_by_user(message.from_user.id)
    if existing and db.get_bool("one_per_user"):
        await message.answer("Sizda allaqachon sertifikat mavjud 👇")
        await utils.send_certificate(bot, message.chat.id, existing)
        return
    await state.set_state(Reg.name)
    await message.answer(texts.ASK_NAME, reply_markup=kb.cancel_kb())


@router.callback_query(F.data == "sub:check")
async def sub_check(call: CallbackQuery, bot: Bot, state: FSMContext):
    missing = await utils.check_subscription(bot, call.from_user.id)
    if missing:
        await call.answer(texts.SUB_NOT_YET, show_alert=True)
        return
    await call.answer(texts.SUB_OK)
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer(texts.SUB_OK,
                              reply_markup=kb.main_menu(utils.is_admin(call.from_user.id)))


@router.message(Reg.name, F.text)
async def reg_name(message: Message, state: FSMContext):
    ok, result = utils.validate_name(message.text)
    if not ok:
        await message.answer(result)
        return
    await state.update_data(name=result)
    await state.set_state(Reg.confirm)
    await message.answer(texts.CONFIRM_NAME.format(name=utils.esc(result)),
                         reply_markup=kb.confirm_name_kb())


@router.callback_query(Reg.confirm, F.data == "name:retry")
async def reg_retry(call: CallbackQuery, state: FSMContext):
    await state.set_state(Reg.name)
    await call.message.edit_text(texts.ASK_NAME)
    await call.answer()


@router.callback_query(Reg.confirm, F.data == "name:ok")
async def reg_ok(call: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    name = data.get("name")
    await state.clear()
    if not name:
        await call.answer("Qaytadan boshlang", show_alert=True)
        return
    await call.answer()
    try:
        await call.message.edit_text(texts.GENERATING)
    except Exception:
        pass

    db.set_full_name(call.from_user.id, name)
    existing = db.get_cert_by_user(call.from_user.id)
    if existing and db.get_bool("one_per_user"):
        cert = existing
    else:
        cert_no = db.next_cert_no()
        db.create_certificate(cert_no, call.from_user.id, name)
        cert = db.get_cert_by_no(cert_no)

    await utils.send_certificate(bot, call.message.chat.id, cert)
    await bot.send_message(call.message.chat.id, db.get_setting("success_text"),
                           reply_markup=kb.main_menu(utils.is_admin(call.from_user.id)))
    if not existing:
        await utils.notify_admins(
            bot, "🆕 Yangi sertifikat: <b>%s</b>\n🔢 <code>%s</code>\n👤 @%s"
                 % (utils.esc(name), cert["cert_no"], call.from_user.username or "-"))


@router.message(F.text == texts.BTN_MY_CERT)
async def my_cert(message: Message, bot: Bot):
    cert = db.get_cert_by_user(message.from_user.id)
    if not cert:
        await message.answer(texts.NO_CERT_YET)
        return
    await utils.send_certificate(bot, message.chat.id, cert)


# ---------------- savol ----------------
@router.message(F.text == texts.BTN_ASK)
async def ask_start(message: Message, state: FSMContext):
    await state.set_state(Ask.text)
    await message.answer(texts.ASK_QUESTION, reply_markup=kb.cancel_kb())


@router.message(Ask.text, F.text)
async def ask_save(message: Message, state: FSMContext, bot: Bot):
    text = message.text.strip()
    if len(text) < 5:
        await message.answer(texts.QUESTION_TOO_SHORT)
        return
    qid = db.add_question(message.from_user.id, text)
    await state.clear()
    await message.answer(texts.QUESTION_SENT,
                         reply_markup=kb.main_menu(utils.is_admin(message.from_user.id)))
    markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✍️ Javob berish", callback_data="a:qa:%d" % qid)]])
    await utils.notify_admins(
        bot, "💬 <b>Yangi savol #%d</b>\n👤 %s (@%s)\n\n%s"
             % (qid, utils.esc(message.from_user.full_name),
                message.from_user.username or "-", utils.esc(text)),
        reply_markup=markup)
