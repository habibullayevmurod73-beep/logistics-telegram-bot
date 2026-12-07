from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from utils import auth
from keyboards import default as kb
from config import OWNER_ID, CARD_NUMBER, CARD_HOLDER, SUBSCRIPTION_PRICE

# --- Middleware / Check Access ---
async def check_user_access(message: types.Message):
    user_id = message.from_user.id
    
    # Omborchi tekshirish
    if auth.is_worker(user_id):
        return True
    
    if not auth.check_access(user_id):
        # Welcome message for new users
        await message.answer(
            f"👋 <b>Assalomu alaykum, {message.from_user.full_name}!</b>\n\n"
            f"Botdan foydalanish pullik.\n"
            f"Obuna narxi: {SUBSCRIPTION_PRICE} so'm/oy\n\n"
            f"💳 <b>To'lov uchun karta:</b>\n"
            f"`{CARD_NUMBER}`\n"
            f"({CARD_HOLDER})\n\n"
            f"To'lov qilgan bo'lsangiz, adminga xabar berish tugmasini bosing.",
            parse_mode="HTML",
            reply_markup=types.InlineKeyboardMarkup().add(
                types.InlineKeyboardButton("✅ To'lov qildim / Ruxsat so'rash", callback_data=f"request_access:{user_id}")
            )
        )
        return False
    
    # Update info if active
    auth.update_user_info(user_id, message.from_user.username, message.from_user.full_name)
    return True

# --- Access Request Handler ---
async def on_request_access(call: types.CallbackQuery):
    user_id = int(call.data.split(":")[1])
    auth.update_user_info(call.from_user.id, call.from_user.username, call.from_user.full_name)

    # Notify Admin
    try:
        await call.bot.send_message(
            OWNER_ID,
            f"🔔 <b>Yangi foydalanuvchi ruxsat so'ramoqda!</b>\n\n"
            f"👤 Ism: {call.from_user.full_name}\n"
            f"🆔 ID: `{user_id}`\n"
            f"Username: @{call.from_user.username}",
            parse_mode="HTML",
            reply_markup=types.InlineKeyboardMarkup().add(
                types.InlineKeyboardButton("✅ Ruxsat berish (30 kun)", callback_data=f"approve:{user_id}")
            )
        )
        await call.message.edit_text("✅ So'rov adminga yuborildi. Tez orada tasdiqlanadi.")
    except Exception as e:
        await call.message.answer(f"Xatolik: Adminni topib bo'lmadi.\n{e}")
    await call.answer()

async def on_approve_user(call: types.CallbackQuery):
    target_id = int(call.data.split(":")[1])
    auth.add_user(target_id)
    
    # Notify User
    try:
        await call.bot.send_message(target_id, "✅ <b>Tabriklaymiz!</b> Sizga botdan foydalanishga ruxsat berildi.\n /start ni bosing.")
    except:
        pass
        
    await call.message.edit_text(f"✅ ID {target_id} tasdiqlandi va ruxsat berildi.")
    await call.answer()

# --- Main Menu & Navigation ---
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    
    # BIRINCHI: Kutilayotgan fakturalarni yuborish (ruxsatdan oldin!)
    try:
        from utils import data_manager
        from utils.invoice_generator import generate_invoice_image
        from aiogram.types import InputFile
        
        pending = data_manager.get_pending_invoices(user_id)
        if pending:
            await message.answer(f"📨 Sizga {len(pending)} ta sotuv fakturasi kutmoqda...")
            for inv in pending:
                try:
                    # Faktura rasmini generatsiya qilish
                    img_buffer = generate_invoice_image(
                        shipment_id=inv.get('shipment_id', ''),
                        company=inv.get('company', ''),
                        phone=inv.get('phone', ''),
                        products=inv.get('products', []),
                        total_sum=inv.get('total_sum', 0),
                        total_weight=inv.get('total_weight', 0),
                        balance=inv.get('balance', 0),
                        admin_name=inv.get('admin_name', '')
                    )
                    photo = InputFile(img_buffer, filename=f"faktura_{inv.get('shipment_id', '')}.png")
                    
                    invoice_text = inv.get('invoice_text', '')
                    if len(invoice_text) <= 1024:
                        await message.answer_photo(photo, caption=invoice_text, parse_mode="HTML")
                    else:
                        short_cap = (
                            f"✅ № {inv.get('shipment_id', '')} | {inv.get('company', '')}\n"
                            f"💰 {inv.get('total_sum', 0):,.0f} so'm | Qarz: {inv.get('balance', 0):,.0f} so'm"
                        )
                        await message.answer_photo(photo, caption=short_cap, parse_mode="HTML")
                except Exception as e:
                    # Rasm ishlamasa, matn bilan yuborish
                    invoice_text = inv.get('invoice_text', f"Faktura #{inv.get('shipment_id', '')}")
                    await message.answer(invoice_text, parse_mode="HTML")
            
            # Yuborilganlarni tozalash
            data_manager.clear_pending_invoices(user_id)
            await message.answer("✅ Barcha kutilayotgan fakturalar yuborildi!")
    except Exception as e:
        import logging
        logging.error(f"Pending invoices yuborishda xatolik: {e}")
    
    # Keyin oddiy ruxsat tekshiruvi
    if not await check_user_access(message):
        return
    
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    if role == "worker":
        await message.answer("Assalomu alaykum! Siz omborchi sifatida kirdingiz.", reply_markup=kb.main_menu(role))
    else:
        await message.answer("Assalomu alaykum! Logistika va Hisob-kitob botiga xush kelibsiz.", reply_markup=kb.main_menu(role))

async def cmd_cancel(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        await state.finish()
    role = "worker" if auth.is_worker(message.from_user.id) else "boss"
    await message.answer("Amal bekor qilindi.", reply_markup=kb.main_menu(role))

# --- Admin (Owner) Commands ---
async def cmd_myid(message: types.Message):
    await message.answer(f"Sizning ID: `{message.from_user.id}`", parse_mode="Markdown")

async def cmd_grant_access(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return
    try:
        parts = message.text.split()
        target_id = int(parts[1])
        auth.add_user(target_id)
        await message.answer(f"✅ ID {target_id} ga foydalanish huquqi berildi (30 kunga).")
    except (IndexError, ValueError):
        await message.answer("Xato format. Misol: `/grant 12345678`")

async def cmd_admin_users(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return
    
    users = auth.get_users()
    if not users:
        await message.answer("Foydalanuvchilar yo'q.")
        return

    await message.answer("📊 <b>Foydalanuvchilar ro'yxati:</b>", parse_mode="HTML")
    
    for uid, data in users.items():
        is_active = data.get('active', False)
        status = "✅ Aktiv" if is_active else "❌ Bloklangan"
        start = data.get('start_date', "Noma'lum")
        expiry = data.get('expiry', "Noma'lum")
        username = data.get('username')
        fullname = data.get('full_name', "Noma'lum")
        
        user_link = f"@{username}" if username else "Yo'q"
        
        msg = f"👤 <b>{fullname}</b>\n"
        msg += f"🆔 <code>{uid}</code> | {user_link}\n"
        msg += f"📅 Boshlandi: {start}\n"
        msg += f"⏳ Tugaydi: {expiry}\n"
        msg += f"Holati: {status}\n"
        
        kb_user = types.InlineKeyboardMarkup()
        if is_active:
            kb_user.add(types.InlineKeyboardButton("🚫 Obunani to'xtatish", callback_data=f"toggle_user:{uid}:stop"))
        else:
            kb_user.add(types.InlineKeyboardButton("✅ Obunani tiklash (30 kun)", callback_data=f"toggle_user:{uid}:start"))
            
        await message.answer(msg, parse_mode="HTML", reply_markup=kb_user)

async def on_toggle_user_status(call: types.CallbackQuery):
    parts = call.data.split(":")
    uid = int(parts[1])
    action = parts[2]
    
    if action == "stop":
        auth.deactivate_user(uid)
        await call.answer("Obuna to'xtatildi", show_alert=True)
    else:
        auth.activate_user(uid)
        await call.answer("Obuna tiklandi (30 kun)", show_alert=True)
    
    # Refresh logic omitted to keep it simple, or reused from old (it was verbose).
    # Just delete message or edit text briefly.
    await call.message.delete()
    await call.bot.send_message(call.from_user.id, "Status o'zgardi. Ro'yxatni yangilang /admin bilan.")


def register_handlers(dp: Dispatcher):
    dp.register_message_handler(cmd_start, commands=['start'])
    dp.register_message_handler(cmd_myid, commands=['myid'])
    dp.register_message_handler(cmd_grant_access, commands=['grant'])
    dp.register_message_handler(cmd_admin_users, commands=['users', 'admin'])
    dp.register_message_handler(cmd_cancel, state='*', text="🔙 Bekor qilish")
    
    dp.register_callback_query_handler(on_request_access, text_startswith="request_access:")
    dp.register_callback_query_handler(on_approve_user, text_startswith="approve:")
    dp.register_callback_query_handler(on_toggle_user_status, text_startswith="toggle_user:")
