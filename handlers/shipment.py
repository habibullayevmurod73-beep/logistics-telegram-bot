from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InputFile, InlineKeyboardMarkup, InlineKeyboardButton
from utils import data_manager, auth
from utils.invoice_generator import generate_invoice_image
from keyboards import default as kb
from states import NewShipment
from datetime import datetime
from handlers.extras import log_action, check_debt_limit

# --- Inline so'rov: xaridorga yuborishni so'rash ---
_pending_invoices: dict = {}  # {user_id: invoice_data}
_processing_confirm: set = set()  # Yuk 2 marta yozilishining oldini olish uchun

# === 1-BOSQICH: Firma tanlash ===
async def start_shipment(message: types.Message):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    
    if not companies:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("Avval firma qo'shing!", reply_markup=kb.main_menu(role))
        return
    await NewShipment.select_company.set()
    await message.answer("1️⃣ Qaysi firmaga yuk yozamiz?", reply_markup=kb.get_companies_keyboard(companies))

# === 2-BOSQICH: Mahsulot tanlash ===
async def process_shipment_company(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['company'] = message.text
        data['products'] = []
    
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    products = data_manager.get_products(effective_id)
    if not products:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("Avval mahsulot qo'shing!", reply_markup=kb.main_menu(role))
        await state.finish()
        return
        
    await NewShipment.select_product.set()
    await message.answer("2️⃣ Mahsulotni tanlang:", reply_markup=kb.get_products_keyboard(list(products.keys())))

# === 3-BOSQICH: Narx kiritish ===
async def process_shipment_product(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    product_name = message.text
    products = data_manager.get_products(effective_id)
    
    if product_name not in products:
        await message.answer("Ro'yxatdan tanlang.")
        return

    async with state.proxy() as data:
        data['current_product'] = product_name
        price = data_manager.get_product_price(effective_id, data['company'], product_name)
        data['current_price'] = price
        data['current_unit'] = products[product_name].get('unit', 'dona')
    
    await NewShipment.enter_price.set()
    await message.answer(
        f"3️⃣ <b>{product_name}</b> narxini kiriting:\n"
        f"(Hozirgi narx: {price:,.0f} so'm)",
        parse_mode="HTML",
        reply_markup=kb.cancel_keyboard()
    )

# === 4-BOSQICH: Miqdor (kg yoki dona) ===
async def process_shipment_price(message: types.Message, state: FSMContext):
    try:
        price = float(message.text.replace(" ", "").replace(",", ""))
        async with state.proxy() as data:
            data['current_price'] = price
            
        await NewShipment.select_unit.set()
        
        unit_kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        unit_kb.row("📦 Dona", "⚖️ Kg")
        unit_kb.add("🔙 Bekor qilish")
        
        await message.answer(
            f"4️⃣ O'lchov birligini tanlang:",
            reply_markup=unit_kb
        )
    except ValueError:
        await message.answer("Raqam kiriting.")

# === 4b: Miqdor kiritish ===
async def process_shipment_unit(message: types.Message, state: FSMContext):
    text = message.text
    if text == "📦 Dona":
        unit = "dona"
    elif text == "⚖️ Kg":
        unit = "kg"
    else:
        await message.answer("Iltimos, '📦 Dona' yoki '⚖️ Kg' ni tanlang.")
        return
    
    async with state.proxy() as data:
        data['current_unit'] = unit
    
    await NewShipment.enter_count.set()
    await message.answer(
        f"Miqdorni kiriting ({unit}):",
        reply_markup=kb.cancel_keyboard()
    )

# === 5-BOSQICH: Yana mahsulot / Tayyor ===
async def process_shipment_count(message: types.Message, state: FSMContext):
    try:
        count = float(message.text.replace(" ", "").replace(",", ""))
        async with state.proxy() as data:
            unit = data.get('current_unit', 'dona')
            product_info = {
                'name': data['current_product'],
                'count': count,
                'price': data['current_price'],
                'unit': unit,
                'total': count * data['current_price']
            }
            
            if 'products' not in data:
                data['products'] = []
            data['products'].append(product_info)
            
            kb_decision = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb_decision.add("✅ Tayyor")
            kb_decision.add("➕ Yana mahsulot qo'shish")
            
            await NewShipment.add_more.set()
            
            summary = (
                f"✅ Qo'shildi: <b>{product_info['name']}</b>\n"
                f"📊 {count:g} {unit} x {product_info['price']:,.0f} = {product_info['total']:,.0f} so'm\n\n"
                f"5️⃣ Yana mahsulot qo'shasizmi?"
            )
            await message.answer(summary, parse_mode="HTML", reply_markup=kb_decision)
    except ValueError:
        await message.answer("Raqam kiriting.")

async def process_shipment_add_more(message: types.Message, state: FSMContext):
    if message.text == "➕ Yana mahsulot qo'shish":
        user_id = message.from_user.id
        effective_id = auth.get_effective_user_id(user_id)
        products = data_manager.get_products(effective_id)
        
        await NewShipment.select_product.set()
        await message.answer("2️⃣ Mahsulotni tanlang:", reply_markup=kb.get_products_keyboard(list(products.keys())))
        
    elif message.text == "✅ Tayyor":
        await _show_shipment_confirmation(message, state)
    else:
        await message.answer("Iltimos, tugmalardan birini tanlang.")

# === 6-BOSQICH: Tasdiqlash ===
async def _show_shipment_confirmation(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        products_list = data.get('products', [])
        company = data['company']
        total_sum = sum(p['total'] for p in products_list)
        
        msg = f"6️⃣ <b>Tasdiqlash:</b>\n\n"
        msg += f"🏢 Firma: <b>{company}</b>\n\n"
        
        for i, p in enumerate(products_list, 1):
            msg += f"📦 {i}. {p['name']}\n"
            msg += f"   {p['count']:g} {p['unit']} x {p['price']:,.0f} = {p['total']:,.0f} so'm\n\n"
        
        msg += f"━━━━━━━━━━━━━━━━\n"
        msg += f"💰 <b>Jami: {total_sum:,.0f} so'm</b>\n\n"
        msg += f"Tasdiqlaysizmi?"
        
        confirm_kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        confirm_kb.row("✅ Ha", "❌ Yo'q")
        await message.answer(msg, parse_mode="HTML", reply_markup=confirm_kb)
        await NewShipment.confirm.set()

async def process_shipment_confirm(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    
    if message.text == '✅ Ha':
        # Double-submit himoyasi: agar allaqachon qayta ishlanayotgan bo'lsa — e'tibor berma
        if user_id in _processing_confirm:
            return
        _processing_confirm.add(user_id)
        
        try:
            effective_id = auth.get_effective_user_id(user_id)
            admin_name = message.from_user.full_name
            role = "worker" if auth.is_worker(user_id) else "boss"
        
            async with state.proxy() as data:
                company = data['company']
                products_list = data.get('products', [])
                
                if not products_list:
                    await message.answer("Xatolik: Mahsulotlar ro'yxati bo'sh.", reply_markup=kb.main_menu(role))
                    await state.finish()
                    return
                
                config = data_manager.get_company_config(effective_id, company)
                phone = config.get('phone', 'Mavjud emas')
                
                shipment_id = None
                total_sum = 0
                
                for product_info in products_list:
                    result = await data_manager.add_transaction(
                        effective_id, company, "Yuk", 
                        product_info['name'], 
                        product_info['count'], 
                        product_info['price'], 
                        product_info['total']
                    )
                    
                    if result:
                        try:
                            result_id, row_num = result
                        except (TypeError, ValueError):
                            await message.answer(f"⚠️ Xatolik: {company} uchun noto'g'ri natija.")
                            continue
                        
                        if shipment_id is None:
                            shipment_id = result_id
                        
                        # Undo uchun
                        from utils.undo_manager import set_last_action
                        set_last_action(user_id, 'shipment', {
                            'company': company,
                            'row': row_num,
                            'id': result_id
                        })
                    else:
                        await message.answer(f"⚠️ Xatolik: {company} uchun ma'lumot yozib bo'lmadi.")
                        continue
                    
                    
                    total_sum += product_info['total']
                
                if shipment_id:
                    kirim, chiqim, balance = await data_manager.get_balance(effective_id, company)
                    date_str = datetime.now().strftime("%d.%m.%Y")
                    total_weight = sum(p['count'] for p in products_list if p.get('unit') == 'kg')
                    
                    # ===== MATN TAYYORLASH =====
                    invoice = (
                        f"✅ <b>Savdo yakunlandi!</b>\n"
                        f"№ {shipment_id}\n"
                        f"📅 Sana: {date_str}\n"
                        f"👤 Mijoz: {company}\n\n"
                    )
                    
                    for i, p in enumerate(products_list, 1):
                        item_id = shipment_id + i - 1 if isinstance(shipment_id, int) else f"{shipment_id}.{i}"
                        invoice += f"🆔 {item_id} | 📦 {p['name']}\n"
                        invoice += f"📊 {p['count']:g} x {p['price']:,.0f} = {p['total']:,.0f} so'm\n"
                        invoice += "━━━━━━━━━━━━━━━━\n"
                    
                    invoice += f"\n📦 Jami mahsulotlar: {len(products_list)}\n"
                    invoice += (
                        f"💰 Jami summa: {total_sum:,.0f} so'm\n"
                        f"🏦 <b>Umumiy qarz: {balance:,.0f} so'm</b>"
                    )
                    
                    # ===== RASM + MATN BIRGALIKDA =====
                    try:
                        img_buffer = generate_invoice_image(
                            shipment_id=shipment_id,
                            company=company,
                            phone=phone,
                            products=products_list,
                            total_sum=total_sum,
                            total_weight=total_weight,
                            balance=balance,
                            admin_name=admin_name
                        )
                        photo = InputFile(img_buffer, filename=f"faktura_{shipment_id}.png")
                        
                        if len(invoice) <= 1024:
                            await message.answer_photo(photo, caption=invoice, parse_mode="HTML", reply_markup=kb.main_menu(role))
                        else:
                            short_cap = f"✅ Savdo yakunlandi! № {shipment_id}\n👤 {company}\n💰 {total_sum:,.0f} so'm\n🏦 Qarz: {balance:,.0f} so'm"
                            await message.answer_photo(photo, caption=short_cap, parse_mode="HTML")
                            await message.answer(invoice, parse_mode="HTML", reply_markup=kb.main_menu(role))
                            
                    except Exception as e:
                        await message.answer(f"⚠️ Rasm: {e}")
                        await message.answer(invoice, parse_mode="HTML", reply_markup=kb.main_menu(role))
                    
                    # ===== XARIDORGA JO'NATISH SO'ROVI =====
                    company_id = data_manager.get_company_id(effective_id, company)
                    
                    # So'rov ma'lumotlarini vaqtinchalik saqlaymiz
                    _pending_invoices[user_id] = {
                        'effective_id': effective_id,
                        'company_id': company_id,
                        'company': company,
                        'invoice': invoice,
                        'products_list': products_list,
                        'total_sum': total_sum,
                        'total_weight': total_weight,
                        'balance': balance,
                        'phone': phone,
                        'admin_name': admin_name,
                        'shipment_id': shipment_id,
                        'role': role
                    }
                    
                    if company_id:
                        # ID bor — so'rov chiqar
                        ikb = InlineKeyboardMarkup()
                        ikb.row(
                            InlineKeyboardButton("✅ Ha, jo'nat", callback_data="send_invoice:yes"),
                            InlineKeyboardButton("❌ Yo'q", callback_data="send_invoice:no")
                        )
                        await message.answer(
                            f"📨 <b>{company}</b> ga faktura jo'natilsinmi?",
                            parse_mode="HTML",
                            reply_markup=ikb
                        )
                    else:
                        # ID yo'q — so'ramas
                        await message.answer("ℹ️ Xaridor Telegram ID'si yo'q, faktura yuborilmaydi.")
                    
                    # Audit log
                    log_action(user_id, "Yuk yozish", f"{company}: {total_sum:,.0f} so'm ({len(products_list)} ta mahsulot)")
                    
                    # Qarz limiti tekshirish
                    await check_debt_limit(message.bot, effective_id, company, balance)
                    
                    # Admin ↔ Omborchi xabar yuborish
                    from handlers.extras import notify_partners
                    notify_msg = (
                        f"📦 <b>Yangi yuk yozildi!</b>\n\n"
                        f"🏢 Firma: {company}\n"
                        f"📦 Mahsulotlar: {len(products_list)} ta\n"
                        f"💰 Jami: {total_sum:,.0f} so'm\n"
                        f"🏦 Qarz: {balance:,.0f} so'm"
                    )
                    await notify_partners(message.bot, user_id, notify_msg)

                else:
                     await message.answer("Xatolik.", reply_markup=kb.main_menu(role))
        
        finally:
            # Himoyani har doim olib tashlash (hatto xatolik bo'lsa ham)
            _processing_confirm.discard(user_id)
            await state.finish()

    else:
        role = "worker" if auth.is_worker(message.from_user.id) else "boss"
        await message.answer("❌ Bekor qilindi.", reply_markup=kb.main_menu(role))
        await state.finish()


async def process_send_invoice_callback(call: types.CallbackQuery):
    """Xaridorga faktura jo'natishni tasdiqlash callback"""
    user_id = call.from_user.id
    action = call.data.split(':')[1]  # 'yes' yoki 'no'
    
    await call.answer()
    
    pending = _pending_invoices.pop(user_id, None)
    if not pending:
        await call.message.edit_text("⚠️ Ma'lumot topilmadi (muddati o'tdi).")
        return
    
    if action == 'no':
        await call.message.edit_text("❌ Faktura yuborilmadi.")
        return
    
    # Ha — yuboramiz
    company_id = pending['company_id']
    company = pending['company']
    if not company_id:
        await call.message.edit_text("⚠️ Xaridor Telegram ID'si yo'q.")
        return
    
    try:
        img_buffer = generate_invoice_image(
            shipment_id=pending['shipment_id'],
            company=company,
            phone=pending['phone'],
            products=pending['products_list'],
            total_sum=pending['total_sum'],
            total_weight=pending['total_weight'],
            balance=pending['balance'],
            admin_name=pending['admin_name']
        )
        photo = InputFile(img_buffer, filename=f"faktura_{pending['shipment_id']}.png")
        invoice = pending['invoice']
        
        if len(invoice) <= 1024:
            await call.message.bot.send_photo(company_id, photo, caption=invoice, parse_mode="HTML")
        else:
            short_cap = (
                f"✅ № {pending['shipment_id']} | {company}\n"
                f"💰 {pending['total_sum']:,.0f} so'm | Qarz: {pending['balance']:,.0f} so'm"
            )
            await call.message.bot.send_photo(company_id, photo, caption=short_cap, parse_mode="HTML")
        
        await call.message.edit_text(f"✅ {company} ga faktura yuborildi!")
    except Exception as e:
        await call.message.edit_text(f"⚠️ Yuborishda xato: {e}")


def register_handlers(dp: Dispatcher):
    dp.register_message_handler(start_shipment, text="📦 Yuk yozish")
    dp.register_message_handler(process_shipment_company, state=NewShipment.select_company)
    dp.register_message_handler(process_shipment_product, state=NewShipment.select_product)
    dp.register_message_handler(process_shipment_price, state=NewShipment.enter_price)
    dp.register_message_handler(process_shipment_unit, state=NewShipment.select_unit)
    dp.register_message_handler(process_shipment_count, state=NewShipment.enter_count)
    dp.register_message_handler(process_shipment_add_more, state=NewShipment.add_more)
    dp.register_message_handler(process_shipment_confirm, state=NewShipment.confirm)
    dp.register_callback_query_handler(process_send_invoice_callback, lambda c: c.data and c.data.startswith('send_invoice:'))
