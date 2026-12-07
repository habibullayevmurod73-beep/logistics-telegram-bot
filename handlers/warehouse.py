from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from utils import auth
from keyboards import default as kb
from states import AddWorker
from config import OWNER_ID

# --- 👷 Omborchilar paneli ---
async def show_warehouse_panel(message: types.Message):
    user_id = message.from_user.id
    if user_id != OWNER_ID and not auth.is_admin(user_id):
        await message.answer("⛔ Faqat bosh omborchi uchun.")
        return
    
    workers = auth.get_workers(user_id)
    
    msg = "👷 <b>Omborchilar paneli</b>\n\n"
    
    if workers:
        for i, (wid, info) in enumerate(workers.items(), 1):
            name = info.get("name", "Noma'lum")
            added = info.get("added_at", "—")
            msg += f"{i}. {name} (ID: <code>{wid}</code>)\n"
            msg += f"   📅 Qo'shilgan: {added}\n\n"
    else:
        msg += "Hozircha omborchi yo'q.\n\n"
    
    msg += f"Jami: {len(workers)} ta omborchi"
    
    panel_kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    panel_kb.row("➕ Omborchi qo'shish", "🗑 Omborchi o'chirish")
    panel_kb.add("🔙 Bekor qilish")
    
    await message.answer(msg, parse_mode="HTML", reply_markup=panel_kb)


# --- ➕ Omborchi qo'shish ---
async def start_add_worker(message: types.Message):
    user_id = message.from_user.id
    if user_id != OWNER_ID and not auth.is_admin(user_id):
        await message.answer("⛔ Faqat bosh omborchi uchun.")
        return
    
    await AddWorker.enter_id.set()
    await message.answer(
        "Yangi omborchining Telegram ID sini yuboring.\n\n"
        "💡 ID ni bilish uchun omborchi @userinfobot ga yozsin.",
        reply_markup=kb.cancel_keyboard()
    )


async def process_worker_id(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    
    try:
        worker_id = int(message.text)
    except ValueError:
        await message.answer("Raqam kiriting (Telegram ID).")
        return
    
    if worker_id == user_id:
        await message.answer("O'zingizni omborchi qila olmaysiz.")
        return
    
    if auth.is_worker(worker_id):
        await message.answer("Bu foydalanuvchi allaqachon omborchi sifatida qo'shilgan.")
        await state.finish()
        return
    
    auth.add_worker(user_id, worker_id, name=f"Omborchi-{worker_id}")
    
    await message.answer(
        f"✅ Omborchi qo'shildi!\n"
        f"🆔 ID: <code>{worker_id}</code>\n\n"
        f"Omborchi /start bosishi kerak.",
        parse_mode="HTML",
        reply_markup=kb.main_menu("boss")
    )
    
    # Omborchiga xabar yuborish
    try:
        await message.bot.send_message(
            worker_id,
            "✅ Sizga omborchi ruxsati berildi!\n"
            "/start tugmasini bosing.",
        )
    except Exception:
        await message.answer("⚠️ Omborchiga xabar yuborib bo'lmadi (bot ni boshmagan bo'lishi mumkin).")
    
    await state.finish()


# --- 🗑 Omborchi o'chirish ---
async def start_remove_worker(message: types.Message):
    user_id = message.from_user.id
    if user_id != OWNER_ID and not auth.is_admin(user_id):
        await message.answer("⛔ Faqat bosh omborchi uchun.")
        return
    
    workers = auth.get_workers(user_id)
    if not workers:
        await message.answer("Omborchilar yo'q.", reply_markup=kb.main_menu("boss"))
        return
    
    remove_kb = types.InlineKeyboardMarkup()
    for wid, info in workers.items():
        name = info.get("name", f"ID: {wid}")
        remove_kb.add(types.InlineKeyboardButton(f"❌ {name} ({wid})", callback_data=f"rm_worker:{wid}"))
    
    await message.answer("Qaysi omborchini o'chiramiz?", reply_markup=remove_kb)


async def on_remove_worker(call: types.CallbackQuery):
    worker_id = int(call.data.split(":")[1])
    
    if auth.remove_worker(worker_id):
        await call.message.edit_text(f"✅ Omborchi (ID: {worker_id}) o'chirildi.")
        # Omborchiga xabar
        try:
            await call.bot.send_message(worker_id, "⚠️ Sizning omborchi huquqingiz bekor qilindi.")
        except:
            pass
    else:
        await call.message.edit_text("Xatolik: Omborchi topilmadi.")
    await call.answer()


def register_handlers(dp: Dispatcher):
    dp.register_message_handler(show_warehouse_panel, text="👷 Omborchilar")
    dp.register_message_handler(start_add_worker, text="➕ Omborchi qo'shish")
    dp.register_message_handler(process_worker_id, state=AddWorker.enter_id)
    dp.register_message_handler(start_remove_worker, text="🗑 Omborchi o'chirish")
    dp.register_callback_query_handler(on_remove_worker, text_startswith="rm_worker:")
