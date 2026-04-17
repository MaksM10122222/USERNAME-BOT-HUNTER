#!/usr/bin/env python3
"""
TELEGRAM USERNAME HUNTER BOT - PYTHONANYWHERE EDITION
ДЛЯ СТАРЫХ ВЕРСИЙ AIOGRAM
"""

import random
import string
import asyncio
from datetime import datetime

# СТАВИМ СТАРУЮ ВЕРСИЮ
# pip install aiogram==2.25.1

from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.utils.executor import start_polling

# ===== КОНФИГ =====
BOT_TOKEN = "ТВОЙ_ТОКЕН_ОТ_БОТА_ОТЦА"
ADMIN_ID = 123456789

# ===== ИНИЦИАЛИЗАЦИЯ =====
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)
dp.middleware.setup(LoggingMiddleware())

search_active = False
found_usernames = []
current_task = None

# ===== ПРОВЕРКА ЮЗЕРНЕЙМА =====
async def check_username(username):
    try:
        await bot.get_chat(f"@{username}")
        return False
    except Exception as e:
        if "user not found" in str(e).lower():
            return True
        return False

# ===== ГЕНЕРАЦИЯ =====
def generate_usernames_by_mask(mask):
    positions = [i for i, ch in enumerate(mask) if ch == '?']
    if not positions:
        yield mask
        return
    
    letters = string.ascii_lowercase
    
    def generate(current, depth):
        if depth == len(positions):
            yield current
            return
        pos = positions[depth]
        for letter in letters:
            current_list = list(current)
            current_list[pos] = letter
            yield from generate(''.join(current_list), depth + 1)
    
    yield from generate(mask, 0)

def generate_random_usernames(count=50):
    for _ in range(count):
        length = random.randint(3, 5)
        yield ''.join(random.choices(string.ascii_lowercase, k=length))

# ===== ПОИСК =====
async def search_usernames(chat_id, filter_type, filter_value=None):
    global search_active, found_usernames
    
    search_active = True
    found_usernames = []
    checked = 0
    
    if filter_type == "mask":
        usernames = list(generate_usernames_by_mask(filter_value))
        await bot.send_message(chat_id, f"🎯 МАСКА: {filter_value}\n📊 ВАРИАНТОВ: {len(usernames)}")
    else:
        usernames = list(generate_random_usernames(100))
        await bot.send_message(chat_id, f"🎲 СЛУЧАЙНЫЙ ПОИСК\n📊 ПРОВЕРЮ: {len(usernames)}")
    
    status_msg = await bot.send_message(chat_id, "🔍 НАЧИНАЮ ПОИСК...")
    
    for idx, username in enumerate(usernames):
        if not search_active:
            await bot.send_message(chat_id, "⏹ ПОИСК ОСТАНОВЛЕН")
            break
        
        checked += 1
        is_free = await check_username(username)
        
        if is_free:
            found_usernames.append(username)
            await bot.send_message(
                chat_id,
                f"✅ НАЙДЕН! @{username}\n"
                f"📏 ДЛИНА: {len(username)}\n"
                f"🎯 НАЙДЕНО: {len(found_usernames)}"
            )
        
        if idx % 20 == 0:
            try:
                await status_msg.edit_text(
                    f"🔍 ПОИСК...\n"
                    f"✅ {checked}/{len(usernames)}\n"
                    f"🎯 НАЙДЕНО: {len(found_usernames)}"
                )
            except:
                pass
        
        await asyncio.sleep(1.5)
    
    await bot.send_message(
        chat_id,
        f"🏁 ГОТОВО!\n"
        f"✅ ПРОВЕРЕНО: {checked}\n"
        f"🎯 НАЙДЕНО: {len(found_usernames)}"
    )

# ===== КЛАВИАТУРЫ =====
def get_main_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("🔍 ПОИСК", callback_data="search"),
        InlineKeyboardButton("🎯 ФИЛЬТР", callback_data="filter"),
        InlineKeyboardButton("⏹ СТОП", callback_data="stop"),
        InlineKeyboardButton("📊 СТАТУС", callback_data="status")
    )
    return keyboard

def get_filter_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("📝 МАСКА", callback_data="filter_mask"),
        InlineKeyboardButton("🎲 СЛУЧАЙНЫЙ", callback_data="filter_random"),
        InlineKeyboardButton("⬅️ НАЗАД", callback_data="back")
    )
    return keyboard

# ===== ОБРАБОТЧИКИ =====
@dp.message_handler(commands=['start'])
async def start_cmd(message: types.Message):
    await message.reply(
        "🤖 USERNAME HUNTER BOT\n"
        "🔍 ИЩУ СВОБОДНЫЕ ЮЗЕРНЕЙМЫ\n\n"
        "👇 ВЫБИРИ:",
        reply_markup=get_main_keyboard()
    )

@dp.message_handler(commands=['search'])
async def search_cmd(message: types.Message):
    global search_active, current_task
    
    if search_active:
        await message.reply("⚠️ ПОИСК УЖЕ ИДЕТ! /stop")
        return
    
    current_task = asyncio.create_task(
        search_usernames(message.chat.id, "random")
    )

@dp.message_handler(commands=['stop'])
async def stop_cmd(message: types.Message):
    global search_active
    search_active = False
    await message.reply("⏹ ОСТАНОВЛЕНО")

@dp.message_handler(commands=['filter'])
async def filter_cmd(message: types.Message):
    await message.reply("🎯 ВЫБЕРИ ФИЛЬТР:", reply_markup=get_filter_keyboard())

@dp.callback_query_handler(lambda c: c.data == "search")
async def cb_search(callback_query: types.CallbackQuery):
    global search_active, current_task
    
    if not search_active:
        await bot.answer_callback_query(callback_query.id)
        current_task = asyncio.create_task(
            search_usernames(callback_query.message.chat.id, "random")
        )
        await bot.edit_message_text(
            "🔍 ЗАПУЩЕНО...",
            callback_query.message.chat.id,
            callback_query.message.message_id
        )
    else:
        await bot.answer_callback_query(callback_query.id, "⚠️ ПОИСК ИДЕТ!", show_alert=True)

@dp.callback_query_handler(lambda c: c.data == "filter")
async def cb_filter(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)
    await bot.edit_message_text(
        "🎯 ВЫБЕРИ ТИП:",
        callback_query.message.chat.id,
        callback_query.message.message_id,
        reply_markup=get_filter_keyboard()
    )

@dp.callback_query_handler(lambda c: c.data == "filter_mask")
async def cb_mask(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)
    await bot.send_message(
        callback_query.message.chat.id,
        "📝 ВВЕДИ МАСКУ\n"
        "ПРИМЕР: a?b\n"
        "? - ЛЮБАЯ БУКВА"
    )
    # ТУТ НУЖЕН ДОПОЛНИТЕЛЬНЫЙ ХЭНДЛЕР ДЛЯ ТЕКСТА

@dp.callback_query_handler(lambda c: c.data == "filter_random")
async def cb_random(callback_query: types.CallbackQuery):
    global search_active, current_task
    
    if not search_active:
        await bot.answer_callback_query(callback_query.id)
        current_task = asyncio.create_task(
            search_usernames(callback_query.message.chat.id, "random")
        )
        await bot.edit_message_text(
            "🎲 ЗАПУЩЕН СЛУЧАЙНЫЙ ПОИСК...",
            callback_query.message.chat.id,
            callback_query.message.message_id
        )
    else:
        await bot.answer_callback_query(callback_query.id, "⚠️ ПОИСК ИДЕТ!", show_alert=True)

@dp.callback_query_handler(lambda c: c.data == "stop")
async def cb_stop(callback_query: types.CallbackQuery):
    global search_active
    search_active = False
    await bot.answer_callback_query(callback_query.id)
    await bot.edit_message_text(
        "⏹ ОСТАНОВЛЕНО",
        callback_query.message.chat.id,
        callback_query.message.message_id,
        reply_markup=get_main_keyboard()
    )

@dp.callback_query_handler(lambda c: c.data == "status")
async def cb_status(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)
    await bot.edit_message_text(
        f"📊 СТАТУС\n"
        f"🔍 ПОИСК: {'АКТИВЕН' if search_active else 'НЕТ'}\n"
        f"🎯 НАЙДЕНО: {len(found_usernames)}",
        callback_query.message.chat.id,
        callback_query.message.message_id,
        reply_markup=get_main_keyboard()
    )

@dp.callback_query_handler(lambda c: c.data == "back")
async def cb_back(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)
    await bot.edit_message_text(
        "🤖 ГЛАВНОЕ МЕНЮ",
        callback_query.message.chat.id,
        callback_query.message.message_id,
        reply_markup=get_main_keyboard()
    )

if __name__ == "__main__":
    print("""
    ╔════════════════════════════════════╗
    ║  TELEGRAM HUNTER BOT - PYTHONANY   ║
    ║  ЗАПУСКАЮСЬ НАХУЙ...               ║
    ╚════════════════════════════════════╝
    """)
    start_polling(dp, skip_updates=True)