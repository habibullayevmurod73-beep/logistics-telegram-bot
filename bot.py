import logging
import logging.handlers
import asyncio
from aiogram import Bot, Dispatcher, executor
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from config import API_TOKEN, OWNER_ID
from handlers import admin, shipment, payment, settings, reports, debt, warehouse, edit, extras, undo
from utils.debt_reminder import reminder_scheduler
from utils.backup_manager import backup_scheduler
from utils.daily_summary import daily_summary_scheduler
from utils.error_handler import register_error_handler

# Rotating log: max 2MB, 5 ta fayl saqlanadi (disk to'lib qolmasin)
log_handler = logging.handlers.RotatingFileHandler(
    'bot_errors.log',
    maxBytes=2 * 1024 * 1024,  # 2 MB
    backupCount=5,
    encoding='utf-8'
)
log_handler.setLevel(logging.INFO)
log_fmt = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
log_handler.setFormatter(log_fmt)

# Console ham ko'rsatsin
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(log_fmt)

logging.basicConfig(level=logging.INFO, handlers=[log_handler, console_handler])


bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

def register_handlers(dp: Dispatcher):
    admin.register_handlers(dp)
    undo.register_handlers(dp)       # Undo early to catch text
    settings.register_handlers(dp)   # Settings first (drivers etc)
    debt.register_handlers(dp)       # Qarz kuzatuv
    warehouse.register_handlers(dp)  # Omborchilar paneli
    extras.register_handlers(dp)     # Qidirish, Eksport, Ombor, Reyting
    shipment.register_handlers(dp)
    payment.register_handlers(dp)
    edit.register_handlers(dp)
    reports.register_handlers(dp)
    # smart.register_handlers(dp) -- Ovozli xabar o'chirilgan
    # Global xato handler — OXIRIDA ro'yxatdan o'tkaziladi
    register_error_handler(dp, bot, OWNER_ID)

async def on_startup(dp):
    """Bot ishga tushganda barcha scheduler'larni boshlash"""
    # MemoryStorage bilan barcha oldingi FSM holatlari o'chib ketadi
    # skip_updates=True eski xabarlarni qayta ishlamaslik uchun (state muammosidan himoya)
    asyncio.create_task(reminder_scheduler(bot, OWNER_ID, check_interval_hours=12))
    asyncio.create_task(backup_scheduler(bot, OWNER_ID, hour=15))
    asyncio.create_task(daily_summary_scheduler(bot, OWNER_ID, hour=16))
    logging.info("✅ Bot ishga tushdi. Barcha scheduler'lar faol.")
    # Egasiga bot qayta ishga tushganini bildirish
    try:
        await bot.send_message(OWNER_ID, "🤖 <b>Bot ishga tushdi!</b>\n\n✅ Tizim tayyor.", parse_mode="HTML")
    except Exception:
        pass

if __name__ == '__main__':
    register_handlers(dp)
    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)
