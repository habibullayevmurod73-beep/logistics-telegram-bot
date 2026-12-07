from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from utils import data_manager, auth
from keyboards import default as kb
from states import AddCompany, AddProduct, Settings, AddDriver
from handlers import edit

from handlers.extras import check_access as check_user_access

# --- Add Company ---
async def start_add_company(message: types.Message):
    if not await check_user_access(message): return
    await AddCompany.name.set()
    await message.answer("Yangi firma nomini kiriting:", reply_markup=kb.cancel_keyboard())

async def process_company_name(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['name'] = message.text
    await AddCompany.next()
    await message.answer("Firma uchun Telefon raqam kiriting (yoki - belgisini yuboring):", reply_markup=kb.cancel_keyboard())

async def process_company_phone(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['phone'] = message.text
    await AddCompany.next()
    await message.answer("Firma uchun Telegram ID ni kiriting (yoki 'cancel' deb yozing).\nID ni bilish uchun @userinfobot dan foydalaning.", reply_markup=kb.cancel_keyboard())

async def process_company_id(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    telegram_id = None
    if message.text.lstrip('-').isdigit():
        telegram_id = int(message.text)
    
    async with state.proxy() as data:
        name = data['name']
        phone = data['phone']
    
    role = "worker" if auth.is_worker(user_id) else "boss"
    if await data_manager.create_company(effective_id, name, telegram_id, phone):
        msg = f"✅ {name} firmasi muvaffaqiyatli qo'shildi!"
        msg += f"\n📞 Tel: {phone}"
        if telegram_id:
            msg += f"\nTelegram ID: {telegram_id}"
        else:
            msg += "\n⚠️ Telegram ID biriktirilmadi. Xabarnoma bormaydi."
        await message.answer(msg, reply_markup=kb.main_menu(role))
    else:
        await message.answer(f"⚠️ {name} allaqachon mavjud.", reply_markup=kb.main_menu(role))
    await state.finish()

# --- Add Product ---
async def start_add_product(message: types.Message):
    if not await check_user_access(message): return
    await AddProduct.name.set()
    await message.answer("Yangi mahsulot nomini kiriting:", reply_markup=kb.cancel_keyboard())

async def process_product_name(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['name'] = message.text
    await AddProduct.next()
    await message.answer("Mahsulot narxini kiriting (so'mda):", reply_markup=kb.cancel_keyboard())

async def process_product_price(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        # Normalize price
        data['price'] = message.text.replace(" ", "").replace(",", "")
    await AddProduct.next()
    await message.answer("O'lchov birligini kiriting (dona, kg, metrkub...):", reply_markup=kb.cancel_keyboard())

async def process_product_unit(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    try:
        async with state.proxy() as data:
            price = float(data['price'])
            name = data['name']
        
        unit = message.text
        # add_product: effective_id bilan saqlash (boss ID bilan mos kelishi uchun)
        effective_id = auth.get_effective_user_id(user_id)
        data_manager.add_product(effective_id, name, price, unit)
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer(f"✅ {name} ({price} so'm / {unit}) qo'shildi!", reply_markup=kb.main_menu(role))
        await state.finish()
    except ValueError:
        await message.answer("Narx raqam bo'lishi kerak. Qaytadan urinib ko'ring.")
        await state.finish()

# --- Drivers Management ---
async def start_drivers(message: types.Message):
    if not await check_user_access(message): return
    await message.answer("Haydovchilar bo'limi:", reply_markup=kb.drivers_menu_keyboard())

async def start_add_driver(message: types.Message):
    await AddDriver.name.set()
    await message.answer("Haydovchi ismini kiriting:", reply_markup=kb.cancel_keyboard())

async def process_driver_name(message: types.Message, state: FSMContext):
    async with state.proxy() as data: data['name'] = message.text
    await AddDriver.phone.set()
    req_phone_kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    req_phone_kb.add(types.KeyboardButton("📞 Kontaktni ulashish", request_contact=True))
    await message.answer("Telefon raqami yoki Telegram ID sini yuboring (kontakt ulashish tavsiya etiladi):", reply_markup=req_phone_kb)

async def process_driver_contact(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    telegram_id = None
    phone = None
    
    if message.contact:
        telegram_id = message.contact.user_id
        phone = message.contact.phone_number
    else:
        try:
            telegram_id = int(message.text)
        except:
             await message.answer("Iltimos, kontaktni ulashing yoki Telegram ID raqamini yozing.")
             return
            
    async with state.proxy() as data:
        name = data['name']
        # add_driver is sync
        data_manager.add_driver(user_id, name, telegram_id, phone)
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer(f"✅ Haydovchi qo'shildi:\n{name} (ID: {telegram_id})", reply_markup=kb.main_menu(role))
    await state.finish()


# --- Settings & Management ---
async def start_settings(message: types.Message):
    companies = data_manager.get_companies(message.from_user.id) # Using async wrapper logic locally if needed, but get_companies is sync in data_manager
    # In Step 86 data_manager.get_companies is sync.
    # In earlier steps I wrapped some sync calls. 
    # To be safe, I'll call it directly since it is sync in file.
    # But wait, create_company is async. 
    # I should check if I made get_companies async in data_manager.
    # In Step 86, `get_companies` is: `def get_companies(user_id): ...` (Sync)
    # But `create_company` wraps `_create_company_sync`.
    # I will assumes get_companies is sync as per file.
    
    kb_set = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb_set.row("🏢 Firma va yozuvlar", "🚚 Haydovchilar")
    kb_set.row("✏️ Mahsulotni tahrirlash", "🗑 Mahsulotni o'chirish")
    kb_set.row("♻️ O'chirilganlarni tiklash", "⚠️ Qarz limiti")
    kb_set.row("📝 Audit log", "⚠️ Barchasini o'chirish")
    kb_set.add("🔙 Bekor qilish")
    await message.answer("⚙️ Sozlamalar bo'limi:", reply_markup=kb_set)
    await Settings.main_menu.set()

async def settings_main_menu(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    text = message.text
    
    if text == "🏢 Firma va yozuvlar":
        effective_id = auth.get_effective_user_id(user_id)
        companies = data_manager.get_companies(effective_id)
        if not companies:
            await message.answer("Firma yo'q.")
            return
        await Settings.select_company.set()
        await message.answer("Qaysi firmani tahrirlaymiz?", reply_markup=kb.get_companies_keyboard(companies))
        
    elif text == "♻️ O'chirilganlarni tiklash":
        deleted = await data_manager.get_deleted_companies(user_id)
        if not deleted:
            await message.answer("Arxiv bo'sh.")
        else:
            kb_list = types.ReplyKeyboardMarkup(resize_keyboard=True)
            for d in deleted: kb_list.add(d)
            kb_list.add("🔙 Bekor qilish")
            await message.answer("Qaysi firmani tiklaymiz?", reply_markup=kb_list)
            await Settings.company_action.set()
            async with state.proxy() as data:
                data['mode'] = 'restore'

    elif text == "🚚 Haydovchilar":
        await state.finish()
        await start_drivers(message)

    elif text == "✏️ Mahsulotni tahrirlash":
        await state.finish()
        await edit.edit_product_start(message)

    elif text == "🗑 Mahsulotni o'chirish":
        await state.finish()
        await edit.delete_product_start(message)

    elif text == "⚠️ Qarz limiti":
        await state.finish()
        from handlers.extras import start_set_debt_limit
        await start_set_debt_limit(message)

    elif text == "📝 Audit log":
        await state.finish()
        from handlers.extras import show_audit_log
        await show_audit_log(message)

    elif text == "⚠️ Barchasini o'chirish":
        await message.answer(
            "⚠️ <b>DIQQAT! BARCHA MA'LUMOTLAR O'CHIRILADI!</b>\n\n"
            "Barcha firmalar, qarzlar, mahsulotlar va tarix tozalanadi.\n"
            "Eski ma'lumotlar arxivlanadi, lekin bot holati 0 ga tushadi.\n\n"
            "Tasdiqlash uchun <b>TASDIQLASH</b> so'zini yozing:",
            parse_mode="HTML",
            reply_markup=kb.cancel_keyboard()
        )
        await Settings.edit_value.set()
        async with state.proxy() as data: data['action'] = 'confirm_reset'

    else:
        role = "worker" if auth.is_worker(message.from_user.id) else "boss"
        await message.answer("Tanlanmadi.", reply_markup=kb.main_menu(role))
        await state.finish()

async def settings_company_selected(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['company'] = message.text
    
    kb_act = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb_act.row("✏️ Nomini o'zgartirish", "📱 Telefonni o'zgartirish")
    kb_act.row("🆔 ID ni o'zgartirish", "💰 Maxsulot narxini o'zgartirish")
    kb_act.row("📝 Yozuvlarni tahrirlash", "🗑 Yozuvni o'chirish")
    kb_act.row("🗑 O'chirish (Arxiv)", "🔥 To'liq o'chirish")
    kb_act.add("🔙 Bekor qilish")
    
    await Settings.company_action.set()
    await message.answer(f"{message.text} ustida qanday amal bajaramiz?", reply_markup=kb_act)

async def settings_company_action(message: types.Message, state: FSMContext):
    action = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    async with state.proxy() as data:
        company = data.get('company')
        mode = data.get('mode')
    
    if mode == 'restore':
        if await data_manager.restore_company(effective_id, message.text):
            role = "worker" if auth.is_worker(message.from_user.id) else "boss"
            await message.answer(f"✅ {message.text} tiklandi!", reply_markup=kb.main_menu(role))
        else:
            role = "worker" if auth.is_worker(message.from_user.id) else "boss"
            await message.answer("Xatolik.", reply_markup=kb.main_menu(role))
        await state.finish()
        return

    if action == "🗑 O'chirish (Arxiv)":
        if await data_manager.delete_company(effective_id, company):
            await message.answer(f"✅ {company} o'chirildi (Arxivga tushdi).", reply_markup=kb.main_menu())
        else:
            await message.answer("Xatolik.")
        await state.finish()
        
    elif action == "✏️ Nomini o'zgartirish":
        await Settings.edit_value.set()
        await message.answer("Yangi nomni kiriting:", reply_markup=kb.cancel_keyboard())
        async with state.proxy() as data: data['action'] = 'rename'
        
    elif action == "📱 Telefonni o'zgartirish":
        await Settings.edit_value.set()
        await message.answer("Yangi telefon raqam kiriting:", reply_markup=kb.cancel_keyboard())
        async with state.proxy() as data: data['action'] = 'phone'
        
    elif action == "🆔 ID ni o'zgartirish":
        await Settings.edit_value.set()
        await message.answer("Yangi Telegram ID kiriting:", reply_markup=kb.cancel_keyboard())
        async with state.proxy() as data: data['action'] = 'id'

    elif action == "💰 Maxsulot narxini o'zgartirish":
        products = data_manager.get_products(effective_id)
        if not products:
             await message.answer("Mahsulotlar yo'q.")
             return
        await Settings.edit_value.set()
        await message.answer("Qaysi mahsulot narxini o'zgartiramiz?", reply_markup=kb.get_products_keyboard(list(products.keys())))
        async with state.proxy() as data: data['action'] = 'select_prod_for_price'

    elif action == "📝 Yozuvlarni tahrirlash":
        await state.finish()
        await edit.edit_transaction_with_company(message, company)

    elif action == "🗑 Yozuvni o'chirish":
        await state.finish()
        await edit.delete_transaction_with_company(message, company)

    elif action == "🔥 To'liq o'chirish":
        await message.answer(
            f"⚠️ DIQQAT! {company} ga tegishli BARCHA ma'lumotlar o'chib ketadi va qayta tiklab bo'lmaydi.\nTasdiqlaysizmi?",
            reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("Ha, o'chirilsin", "Yo'q")
        )
        await Settings.edit_value.set()
        async with state.proxy() as data: data['action'] = 'confirm_delete_all'
    
    else:
        await state.finish()
        await message.answer("Bekor qilindi.", reply_markup=kb.main_menu())

async def settings_process_value(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    val = message.text
    
    async with state.proxy() as data:
        company = data.get('company')
        action = data.get('action')
    
    if action == 'select_prod_for_price':
        products = data_manager.get_products(effective_id)
        if val not in products:
            await message.answer("Mahsulot ro'yxatda yo'q.")
            return
        
        async with state.proxy() as data:
            data['target_product'] = val
            data['action'] = 'set_custom_price_val'
        
        await message.answer(
            f"{company} uchun {val} narxini kiriting "
            f"(hozirgi: {data_manager.get_product_price(effective_id, company, val)}):",
            reply_markup=kb.cancel_keyboard()
        )
        return

    if action == 'set_custom_price_val':
        try:
            price = float(val)
            product = data.get('target_product')
            data_manager.set_custom_price(effective_id, company, product, price)
            await message.answer(f"✅ {company} uchun {product} narxi {price} so'm qilib belgilandi!", reply_markup=kb.main_menu())
            await state.finish()
        except ValueError:
            await message.answer("Raqam kiriting.")
        return

    if action == 'rename':
        if await data_manager.rename_company(effective_id, company, val):
            await message.answer(f"✅ Firma nomi '{val}' ga o'zgardi.", reply_markup=kb.main_menu())
        else:
            await message.answer("Xatolik: Bunday nomli firma mavjud bo'lishi mumkin.")
        await state.finish()
        return

    if action == 'phone':
        if await data_manager.update_company_config(effective_id, company, 'phone', val):
             await message.answer("✅ Telefon raqam yangilandi.", reply_markup=kb.main_menu())
        await state.finish()
        return

    if action == 'id':
        try:
            new_id = int(val)
            if await data_manager.update_company_config(effective_id, company, 'telegram_id', new_id):
                 await message.answer("✅ ID yangilandi.", reply_markup=kb.main_menu())
        except ValueError:
            await message.answer("Raqam kiriting.")
        await state.finish()
        return

    if action == 'confirm_delete_all':
        if val == "Ha, o'chirilsin":
            await data_manager.run_in_thread(
                data_manager._delete_company_completely_sync, effective_id, company
            )
            await message.answer("✅ Firma butunlay o'chirildi.", reply_markup=kb.main_menu())
        else:
            await message.answer("Bekor qilindi.", reply_markup=kb.main_menu())
        await state.finish()

    if action == 'confirm_reset':
        if val == "TASDIQLASH":
            await message.answer("⏳ Barcha ma'lumotlar tozalanmoqda...")
            if await data_manager.reset_data(effective_id):
                await message.answer("✅ <b>Tizim tozalandi!</b>\nBot yangidek ishga tushdi.", parse_mode="HTML", reply_markup=kb.main_menu())
            else:
                 await message.answer("❌ Xatolik yuz berdi.", reply_markup=kb.main_menu())
        else:
            await message.answer("Bekor qilindi (so'z noto'g'ri).", reply_markup=kb.main_menu())
        await state.finish()



def register_handlers(dp: Dispatcher):
    dp.register_message_handler(start_add_company, text="🏢 Yangi firma")
    dp.register_message_handler(process_company_name, state=AddCompany.name)
    dp.register_message_handler(process_company_phone, state=AddCompany.phone)
    dp.register_message_handler(process_company_id, state=AddCompany.telegram_id)
    
    dp.register_message_handler(start_add_product, text="➕ Yangi mahsulot")
    dp.register_message_handler(process_product_name, state=AddProduct.name)
    dp.register_message_handler(process_product_price, state=AddProduct.price)
    dp.register_message_handler(process_product_unit, state=AddProduct.unit)
    
    dp.register_message_handler(start_settings, text="⚙️ Sozlamalar")
    dp.register_message_handler(settings_main_menu, state=Settings.main_menu)
    dp.register_message_handler(settings_company_selected, state=Settings.select_company)
    dp.register_message_handler(settings_company_action, state=Settings.company_action)
    dp.register_message_handler(settings_process_value, state=Settings.edit_value)
    
    # Driver sub-handlers
    dp.register_message_handler(start_add_driver, text="➕ Haydovchi qo'shish")
    dp.register_message_handler(process_driver_name, state=AddDriver.name)
    dp.register_message_handler(process_driver_contact, content_types=['text', 'contact'], state=AddDriver.phone)

