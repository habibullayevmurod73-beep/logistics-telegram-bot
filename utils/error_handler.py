"""
Global Error Handler — barcha bot xatolarini ushlab Telegram'ga xabar yuboradi.
bot.py da register_error_handler(dp, bot, OWNER_ID) bilan ishga tushiriladi.
"""
import logging
import traceback
from datetime import datetime
from aiogram import Dispatcher
from aiogram.utils.exceptions import (
    MessageNotModified, MessageCantBeDeleted,
    BotBlocked, UserDeactivated,
    TelegramAPIError
)

logger = logging.getLogger(__name__)

# Tez-tez chiqadigan "kutilgan" xatolar — Telegram'ga yuborilmaydi, faqat log yoziladi
IGNORED_EXCEPTIONS = (
    MessageNotModified,
    MessageCantBeDeleted,
    BotBlocked,
    UserDeactivated,
)


def register_error_handler(dp: Dispatcher, bot, owner_id: int):
    """
    Global xato handler'ni ro'yxatdan o'tkazish.
    Barcha qayta ishlashda yuz bergan Exception'larni ushlaydi.
    """

    @dp.errors_handler()
    async def global_error_handler(update, exception):
        # Kutilgan / ahamiyatsiz xatolar
        if isinstance(exception, IGNORED_EXCEPTIONS):
            logger.warning(f"[Ignored] {type(exception).__name__}: {exception}")
            return True  # Xatoni "hal qilindi" deb belgila

        # Xato tafsilotlarini log ga yozish
        tb = traceback.format_exc()
        logger.error(f"Unhandled exception on update {update}:\n{tb}")

        # Xabar matni
        now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        exc_name = type(exception).__name__
        exc_msg = str(exception)[:300]  # Juda uzun bo'lmasin

        # Update'dan foydalanuvchi ID'sini olish
        user_id = "Noma'lum"
        handler_name = "Noma'lum"
        try:
            if update.message:
                user_id = update.message.from_user.id
                handler_name = f"message: {update.message.text or update.message.content_type}"
            elif update.callback_query:
                user_id = update.callback_query.from_user.id
                handler_name = f"callback: {update.callback_query.data}"
        except Exception:
            pass

        # Traceback'dan fayl va funksiya nomini olish
        file_line = "?"
        try:
            lines = tb.strip().splitlines()
            # Oxirgi "File ..." qatorni izlash
            for line in reversed(lines):
                if 'File "' in line and 'logistics_bot' in line:
                    file_line = line.strip()
                    break
        except Exception:
            pass

        msg = (
            f"🚨 <b>BOT XATOSI!</b>\n\n"
            f"⏰ <b>Vaqt:</b> {now}\n"
            f"❌ <b>Xato turi:</b> <code>{exc_name}</code>\n"
            f"📝 <b>Xabar:</b> <code>{exc_msg}</code>\n\n"
            f"👤 <b>Foydalanuvchi:</b> <code>{user_id}</code>\n"
            f"⚡ <b>Amal:</b> {handler_name}\n\n"
            f"📁 <b>Qator:</b> <code>{file_line}</code>"
        )

        # Owner'ga Telegram xabari yuborish
        try:
            await bot.send_message(owner_id, msg, parse_mode="HTML")
        except Exception as send_err:
            logger.error(f"Xato xabarini yuborib bo'lmadi: {send_err}")

        return True  # Xatoni "hal qilindi" deb belgila (bot ishlashda davom etadi)
