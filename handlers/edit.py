from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from utils import data_manager, auth
from keyboards import default as kb


from handlers.extras import check_access as check_user_access



# ========== Firma tanlangan holda chaqirish (Sozlamalardan) ==========
async def edit_transaction_with_company(message: types.Message, company: str):
    """Firma allaqachon tanlangan — to'g'ridan-to'g'ri yozuvlarni ko'rsatish"""
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    transactions = await data_manager.get_transactions(effective_id, company, last_n=15)
    
    if not transactions:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Bu firmada yozuvlar yo'q.", reply_markup=kb.main_menu(role))
        return
    
    msg = f"📋 <b>{company}</b> — oxirgi yozuvlar:\n\n"
    for t in transactions:
        emoji = "📦" if t['type'] == 'Yuk' else "💰"
        total_val = float(str(t['total'] or 0).replace(',', '').replace(' ', ''))
        msg += f"<b>#{t['row_num']}</b> {emoji} {t['date'][:10]} | {t['product']} | {total_val:,.0f}\n"
    
    msg += "\n✏️ Tahrirlash uchun <b>qator raqamini</b> yozing (masalan: <b>5</b>):"
    
    state = Dispatcher.get_current().current_state()
    async with state.proxy() as data:
        data['company'] = company
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.cancel_keyboard())
    await state.set_state("edit_tx_row")


async def delete_transaction_with_company(message: types.Message, company: str):
    """Firma allaqachon tanlangan — to'g'ridan-to'g'ri o'chirish ro'yxati"""
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    transactions = await data_manager.get_transactions(effective_id, company, last_n=15)
    
    if not transactions:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Bu firmada yozuvlar yo'q.", reply_markup=kb.main_menu(role))
        return
    
    msg = f"📋 <b>{company}</b> — oxirgi yozuvlar:\n\n"
    for t in transactions:
        emoji = "📦" if t['type'] == 'Yuk' else "💰"
        total_val = float(str(t['total'] or 0).replace(',', '').replace(' ', ''))
        msg += f"<b>#{t['row_num']}</b> {emoji} {t['date'][:10]} | {t['product']} | {total_val:,.0f}\n"
    
    msg += "\n🗑 O'chirish uchun <b>qator raqamini</b> yozing:"
    
    state = Dispatcher.get_current().current_state()
    async with state.proxy() as data:
        data['company'] = company
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.cancel_keyboard())
    await state.set_state("del_tx_row")


# ========== YOZUVLARNI TAHRIRLASH ==========
async def edit_transaction_start(message: types.Message):
    if not await check_user_access(message): return
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    kb_comp = kb.get_companies_keyboard(companies)
    await message.answer("Qaysi firmaning yozuvini tahrirlaymiz?", reply_markup=kb_comp)
    await Dispatcher.get_current().current_state().set_state("edit_tx_company")


async def edit_tx_company(message: types.Message, state: FSMContext):
    company = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    transactions = await data_manager.get_transactions(effective_id, company, last_n=15)
    
    if not transactions:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Bu firmada yozuvlar yo'q.", reply_markup=kb.main_menu(role))
        await state.finish()
        return
    
    msg = f"📋 <b>{company}</b> — oxirgi yozuvlar:\n\n"
    for t in transactions:
        emoji = "📦" if t['type'] == 'Yuk' else "💰"
        total_val = float(str(t['total'] or 0).replace(',', '').replace(' ', ''))
        msg += f"<b>#{t['row_num']}</b> {emoji} {t['date'][:10]} | {t['product']} | {total_val:,.0f}\n"
    
    msg += "\n✏️ Tahrirlash uchun <b>qator raqamini</b> yozing (masalan: <b>5</b>):"
    
    async with state.proxy() as data:
        data['company'] = company
        data['transactions'] = transactions
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.cancel_keyboard())
    await Dispatcher.get_current().current_state().set_state("edit_tx_row")


async def edit_tx_row(message: types.Message, state: FSMContext):
    try:
        row_num = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting.")
        return
    
    async with state.proxy() as data:
        company = data['company']
        data['row_num'] = row_num
    
    # Ushbu yozuvni ko'rsatish
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    transactions = await data_manager.get_transactions(effective_id, company, last_n=100)
    found = None
    for t in transactions:
        if t['row_num'] == row_num:
            found = t
            break
    
    if not found:
        await message.answer("⚠️ Bu raqamdagi yozuv topilmadi.")
        return
    
    total_val = float(str(found['total'] or 0).replace(',', '').replace(' ', ''))
    price_val = float(str(found['price'] or 0).replace(',', '').replace(' ', ''))
    count_val = float(str(found['count'] or 0).replace(',', '').replace(' ', ''))
    
    msg = (
        f"📋 <b>Yozuv #{row_num}</b>\n"
        f"📅 Sana: {found['date']}\n"
        f"📦 Mahsulot: {found['product']}\n"
        f"📊 Soni: {count_val:g}\n"
        f"💲 Narxi: {price_val:,.0f}\n"
        f"💰 Jami: {total_val:,.0f}\n\n"
        f"Nimani o'zgartirmoqchisiz?"
    )
    
    kb_field = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb_field.row("📦 Mahsulot", "📊 Soni")
    kb_field.row("💲 Narx", "💬 Izoh")
    kb_field.row("🔙 Bekor qilish")
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb_field)
    await Dispatcher.get_current().current_state().set_state("edit_tx_field")


async def edit_tx_field(message: types.Message, state: FSMContext):
    text = message.text.strip()
    
    field_map = {
        "📦 Mahsulot": "product",
        "📊 Soni": "count",
        "💲 Narx": "price",
        "💬 Izoh": "comment"
    }
    
    field = field_map.get(text)
    if not field:
        await message.answer("⚠️ Tugmalardan birini tanlang.")
        return
    
    async with state.proxy() as data:
        data['field'] = field
    
    labels = {"product": "mahsulot nomini", "count": "yangi sonni", "price": "yangi narxni", "comment": "yangi izohni"}
    await message.answer(f"Yangi {labels[field]} kiriting:", reply_markup=kb.cancel_keyboard())
    await Dispatcher.get_current().current_state().set_state("edit_tx_value")


async def edit_tx_value(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    async with state.proxy() as data:
        company = data['company']
        row_num = data['row_num']
        field = data['field']
    
    value = message.text.strip()
    
    # Raqamli maydonlar uchun tekshirish
    if field in ('count', 'price'):
        try:
            value = float(value.replace(',', '').replace(' ', ''))
        except ValueError:
            await message.answer("⚠️ Raqam kiriting.")
            return
    
    result = await data_manager.edit_transaction(effective_id, company, row_num, field, value)
    
    if result:
        await message.answer(f"✅ Yozuv #{row_num} muvaffaqiyatli tahrirlandi!", reply_markup=kb.main_menu(role))
    else:
        await message.answer("⚠️ Xatolik yuz berdi.", reply_markup=kb.main_menu(role))
    
    await state.finish()


# ========== YOZUVNI O'CHIRISH ==========
async def delete_transaction_start(message: types.Message):
    if not await check_user_access(message): return
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    kb_comp = kb.get_companies_keyboard(companies)
    await message.answer("Qaysi firmaning yozuvini o'chiramiz?", reply_markup=kb_comp)
    await Dispatcher.get_current().current_state().set_state("del_tx_company")


async def del_tx_company(message: types.Message, state: FSMContext):
    company = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    transactions = await data_manager.get_transactions(effective_id, company, last_n=15)
    
    if not transactions:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Bu firmada yozuvlar yo'q.", reply_markup=kb.main_menu(role))
        await state.finish()
        return
    
    msg = f"📋 <b>{company}</b> — oxirgi yozuvlar:\n\n"
    for t in transactions:
        emoji = "📦" if t['type'] == 'Yuk' else "💰"
        total_val = float(str(t['total'] or 0).replace(',', '').replace(' ', ''))
        msg += f"<b>#{t['row_num']}</b> {emoji} {t['date'][:10]} | {t['product']} | {total_val:,.0f}\n"
    
    msg += "\n🗑 O'chirish uchun <b>qator raqamini</b> yozing:"
    
    async with state.proxy() as data:
        data['company'] = company
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.cancel_keyboard())
    await Dispatcher.get_current().current_state().set_state("del_tx_row")


async def del_tx_row(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    try:
        row_num = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting.")
        return
    
    async with state.proxy() as data:
        company = data['company']
    
    result = await data_manager.delete_transaction_by_row(effective_id, company, row_num)
    
    if result:
        await message.answer(f"✅ Yozuv #{row_num} o'chirildi!", reply_markup=kb.main_menu(role))
    else:
        await message.answer("⚠️ Bu raqamdagi yozuv topilmadi.", reply_markup=kb.main_menu(role))
    
    await state.finish()


# ========== MAHSULOTNI TAHRIRLASH ==========
async def edit_product_start(message: types.Message):
    if not await check_user_access(message): return
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    products = data_manager.get_products(effective_id)
    if not products:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Mahsulotlar yo'q.", reply_markup=kb.main_menu(role))
        return
    
    prod_kb = kb.get_products_keyboard(list(products.keys()))
    await message.answer("Qaysi mahsulotni tahrirlaymiz?", reply_markup=prod_kb)
    await Dispatcher.get_current().current_state().set_state("edit_prod_name")


async def edit_prod_name(message: types.Message, state: FSMContext):
    product_name = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    products = data_manager.get_products(effective_id)
    if product_name not in products:
        await message.answer("⚠️ Bunday mahsulot topilmadi.")
        return
    
    prod = products[product_name]
    price = prod['price'] if isinstance(prod, dict) else prod
    unit = prod.get('unit', 'dona') if isinstance(prod, dict) else 'dona'
    
    async with state.proxy() as data:
        data['product_name'] = product_name
    
    msg = (
        f"📦 <b>{product_name}</b>\n"
        f"💲 Narxi: {price:,.0f}\n"
        f"📏 O'lchov: {unit}\n\n"
        f"Nimani o'zgartirmoqchisiz?"
    )
    
    kb_act = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb_act.row("📝 Nomini o'zgartirish", "💲 Narxini o'zgartirish")
    kb_act.row("📏 O'lchovni o'zgartirish")
    kb_act.row("🔙 Bekor qilish")
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb_act)
    await Dispatcher.get_current().current_state().set_state("edit_prod_action")


async def edit_prod_action(message: types.Message, state: FSMContext):
    text = message.text.strip()
    
    action_map = {
        "📝 Nomini o'zgartirish": "name",
        "💲 Narxini o'zgartirish": "price",
        "📏 O'lchovni o'zgartirish": "unit"
    }
    
    action = action_map.get(text)
    if not action:
        await message.answer("⚠️ Tugmalardan birini tanlang.")
        return
    
    async with state.proxy() as data:
        data['edit_action'] = action
    
    if action == "name":
        await message.answer("Yangi nomni kiriting:", reply_markup=kb.cancel_keyboard())
    elif action == "price":
        await message.answer("Yangi narxni kiriting:", reply_markup=kb.cancel_keyboard())
    elif action == "unit":
        kb_unit = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb_unit.row("📦 dona", "⚖️ kg")
        kb_unit.row("🔙 Bekor qilish")
        await message.answer("O'lchov birligini tanlang:", reply_markup=kb_unit)
    
    await Dispatcher.get_current().current_state().set_state("edit_prod_value")


async def edit_prod_value(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    async with state.proxy() as data:
        product_name = data['product_name']
        action = data['edit_action']
    
    text = message.text.strip()
    
    if action == "name":
        result = await data_manager.edit_product(effective_id, product_name, new_name=text)
    elif action == "price":
        try:
            price = float(text.replace(',', '').replace(' ', ''))
        except ValueError:
            await message.answer("⚠️ Raqam kiriting.")
            return
        result = await data_manager.edit_product(effective_id, product_name, new_price=price)
    elif action == "unit":
        unit = "kg" if "kg" in text else "dona"
        result = await data_manager.edit_product(effective_id, product_name, new_unit=unit)
    else:
        result = False
    
    if result:
        await message.answer(f"✅ Mahsulot muvaffaqiyatli tahrirlandi!", reply_markup=kb.main_menu(role))
    else:
        await message.answer("⚠️ Xatolik yuz berdi.", reply_markup=kb.main_menu(role))
    
    await state.finish()


# ========== MAHSULOTNI O'CHIRISH ==========
async def delete_product_start(message: types.Message):
    if not await check_user_access(message): return
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    products = data_manager.get_products(effective_id)
    if not products:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📭 Mahsulotlar yo'q.", reply_markup=kb.main_menu(role))
        return
    
    prod_kb = kb.get_products_keyboard(list(products.keys()))
    await message.answer("🗑 Qaysi mahsulotni o'chiramiz?", reply_markup=prod_kb)
    await Dispatcher.get_current().current_state().set_state("del_prod_name")


async def del_prod_name(message: types.Message, state: FSMContext):
    product_name = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    result = await data_manager.delete_product(effective_id, product_name)
    
    if result:
        await message.answer(f"✅ \"{product_name}\" o'chirildi!", reply_markup=kb.main_menu(role))
    else:
        await message.answer("⚠️ Bunday mahsulot topilmadi.", reply_markup=kb.main_menu(role))
    
    await state.finish()


def register_handlers(dp: Dispatcher):
    # Yozuvlarni tahrirlash (state handlers)
    dp.register_message_handler(edit_tx_company, state="edit_tx_company")
    dp.register_message_handler(edit_tx_row, state="edit_tx_row")
    dp.register_message_handler(edit_tx_field, state="edit_tx_field")
    dp.register_message_handler(edit_tx_value, state="edit_tx_value")
    
    # Yozuvni o'chirish
    dp.register_message_handler(del_tx_company, state="del_tx_company")
    dp.register_message_handler(del_tx_row, state="del_tx_row")
    
    # Mahsulotni tahrirlash
    dp.register_message_handler(edit_prod_name, state="edit_prod_name")
    dp.register_message_handler(edit_prod_action, state="edit_prod_action")
    dp.register_message_handler(edit_prod_value, state="edit_prod_value")
    
    # Mahsulotni o'chirish
    dp.register_message_handler(del_prod_name, state="del_prod_name")
