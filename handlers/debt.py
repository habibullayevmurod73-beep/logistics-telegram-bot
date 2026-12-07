from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InputFile
from utils import data_manager, auth
from utils.debt_image_generator import generate_debts_image
from keyboards import default as kb
from states import EnterDebt
from datetime import datetime

from handlers.extras import check_access as check_user_access

# --- 📋 Barcha qarzlar (Rasmli) ---
async def show_all_debts(message: types.Message):
    if not await check_user_access(message): return
    
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    companies = data_manager.get_companies(effective_id)
    if not companies:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("Firmalar ro'yxati bo'sh.", reply_markup=kb.main_menu(role))
        return
    
    await message.answer("⏳ Qarzlar hisoboti tayyorlanmoqda...")
    
    debts_data = []
    total_debt = 0
    total_paid = 0
    
    for company in sorted(companies):
        kirim, chiqim, balance = await data_manager.get_balance(effective_id, company)
        debts_data.append({
            'company': company,
            'sales': chiqim,
            'payments': kirim,
            'balance': balance
        })
        if balance > 0:
            total_debt += balance
        total_paid += kirim
    
    try:
        img_buffer = generate_debts_image(debts_data, total_debt, total_paid)
        
        photo = InputFile(img_buffer, filename=f"qarzlar_{datetime.now().strftime('%Y_%m_%d')}.png")
        
        role = "worker" if auth.is_worker(user_id) else "boss"
        caption = (
            f"📋 <b>Barcha qarzlar</b>\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y')}\n\n"
            f"📉 Umumiy qarz: {total_debt:,.0f} so'm\n"
            f"💰 Umumiy to'langan: {total_paid:,.0f} so'm\n"
            f"🏢 Firmalar: {len(debts_data)} ta"
        )
        
        await message.answer_photo(photo, caption=caption, parse_mode="HTML", reply_markup=kb.main_menu(role))
        
    except Exception as e:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer(f"⚠️ Xatolik: {e}", reply_markup=kb.main_menu(role))


# --- ✏️ Qarz kiritish ---
async def start_enter_debt(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    if not companies:
        await message.answer("Avval firma qo'shing!", reply_markup=kb.main_menu("boss"))
        return
    
    await EnterDebt.select_company.set()
    await message.answer("Qaysi firmaga qarz kiritamiz?", reply_markup=kb.get_companies_keyboard(companies))


async def process_debt_company(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['company'] = message.text
    
    await EnterDebt.enter_amount.set()
    await message.answer(f"💰 {message.text} uchun qarz summasini kiriting (so'mda):", reply_markup=kb.cancel_keyboard())


async def process_debt_amount(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    try:
        amount_text = message.text.replace(" ", "").replace(",", "")
        amount = float(amount_text)
        
        async with state.proxy() as data:
            company = data['company']
        
        result = await data_manager.add_transaction(
            effective_id, company, "Boshlang'ich", "Boshlang'ich qarz", 1, amount, amount, "Qo'lda kiritilgan qarz"
        )
        
        if result is not None:
            _, _, balance = await data_manager.get_balance(effective_id, company)
            role = "worker" if auth.is_worker(user_id) else "boss"
            await message.answer(
                f"✅ {company} ga {amount:,.0f} so'm qarz kiritildi.\n"
                f"Jami qarz: {balance:,.0f} so'm",
                reply_markup=kb.main_menu(role)
            )
        else:
            role = "worker" if auth.is_worker(user_id) else "boss"
            await message.answer("Xatolik: Firma topilmadi.", reply_markup=kb.main_menu(role))
        
        await state.finish()
    except ValueError:
        await message.answer("Raqam kiriting.")


def register_handlers(dp: Dispatcher):
    dp.register_message_handler(show_all_debts, text="📋 Barcha qarzlar")
    dp.register_message_handler(start_enter_debt, text="✏️ Qarz kiritish")
    dp.register_message_handler(process_debt_company, state=EnterDebt.select_company)
    dp.register_message_handler(process_debt_amount, state=EnterDebt.enter_amount)
