from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils import data_manager, auth
from keyboards import default as kb
from states import NewPayment
from datetime import datetime
from handlers.extras import log_action

# Vaqtinchalik saqlash: {user_id: payment_data}
_pending_payment_notify: dict = {}

# Double-submit himoyasi
_processing_payment: set = set()

# --- New Payment (Pul Kirimi) ---
async def start_payment(message: types.Message):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    companies = data_manager.get_companies(effective_id)
    if not companies:
        await message.answer("Firma yo'q.", reply_markup=kb.main_menu(role))
        return
    await NewPayment.select_company.set()
    await message.answer("Qaysi firmadan pul keldi?", reply_markup=kb.get_companies_keyboard(companies))

async def process_payment_company(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        data['company'] = message.text
    await NewPayment.enter_amount.set()
    await message.answer("Qancha pul keldi?", reply_markup=kb.cancel_keyboard())

async def process_payment_amount(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    # Double-submit himoyasi
    if user_id in _processing_payment:
        await message.answer("⏳ So'rov qayta ishlanmoqda...")
        return
    _processing_payment.add(user_id)
    
    try:
        text_amount = message.text.replace(" ", "").replace(",", "")
        amount = float(text_amount)
        
        async with state.proxy() as data:
            company = data['company']
            result = await data_manager.add_transaction(
                effective_id, company, "To'lov", "To'lov", 1, amount, amount
            )
            
            if result:
                result_id, row_num = result

                # Undo uchun
                from utils.undo_manager import set_last_action
                set_last_action(user_id, 'payment', {
                    'company': company,
                    'row': row_num,
                    'amount': amount
                })

                _, _, balance = await data_manager.get_balance(effective_id, data['company'])
                msg_text = f"✅ {company} dan {amount:,.0f} so'm qabul qilindi.\nQolgan qarz: {balance:,.0f} so'm"
                await message.answer(msg_text, reply_markup=kb.main_menu(role))
                
                # Audit log
                log_action(effective_id, "To'lov", f"{company} - {amount:,.0f}")
                log_action(user_id, "Pul kirimi", f"{company}: {amount:,.0f} so'm")
                
                # Admin ↔ Omborchi xabar yuborish
                from handlers.extras import notify_partners
                notify_msg = (
                    f"💰 <b>Pul kirimi!</b>\n\n"
                    f"🏢 Firma: {company}\n"
                    f"💵 Summa: {amount:,.0f} so'm\n"
                    f"🏦 Qolgan qarz: {balance:,.0f} so'm"
                )
                await notify_partners(message.bot, user_id, notify_msg)
                
                # ===== XARIDORGA JO'NATISH SO'ROVI =====
                company_id = data_manager.get_company_id(effective_id, company)
                if company_id:
                    # Ma'lumotni saqlaymiz
                    _pending_payment_notify[user_id] = {
                        'company_id': company_id,
                        'company': company,
                        'amount': amount,
                        'balance': balance
                    }
                    ikb = InlineKeyboardMarkup()
                    ikb.row(
                        InlineKeyboardButton("✅ Ha, xabar ber", callback_data="pay_notify:yes"),
                        InlineKeyboardButton("❌ Yo'q", callback_data="pay_notify:no")
                    )
                    await message.answer(
                        f"📨 <b>{company}</b> ga to'lov tasdiqnomasi jo'natilsinmi?",
                        parse_mode="HTML",
                        reply_markup=ikb
                    )
                else:
                    await message.answer("ℹ️ Xaridor Telegram ID'si yo'q.")
    except ValueError:
        await message.answer("Raqam kiriting.")
    finally:
        _processing_payment.discard(user_id)
        await state.finish()


async def process_payment_notify_callback(call: types.CallbackQuery):
    """To'lov tasdiqnomasini xaridorga yuborish callback"""
    user_id = call.from_user.id
    action = call.data.split(':')[1]  # 'yes' yoki 'no'
    
    await call.answer()
    
    pending = _pending_payment_notify.pop(user_id, None)
    if not pending:
        await call.message.edit_text("⚠️ Ma'lumot topilmadi.")
        return
    
    if action == 'no':
        await call.message.edit_text("❌ Xabar yuborilmadi.")
        return
    
    # Ha — yuboramiz
    company_id = pending['company_id']
    company = pending['company']
    amount = pending['amount']
    balance = pending['balance']
    
    try:
        msg_text = (
            f"💰 <b>To'lov qabul qilindi!</b>\n\n"
            f"Summa: {amount:,.0f} UZS\n"
            f"Sana: {datetime.now().strftime('%d.%m.%Y')}\n\n"
            f"<b>Qolgan qarz: {balance:,.0f} UZS</b>"
        )
        await call.message.bot.send_message(company_id, msg_text, parse_mode="HTML")
        await call.message.edit_text(f"✅ {company} ga to'lov tasdiqnomasi yuborildi!")
    except Exception as e:
        await call.message.edit_text(f"⚠️ Yuborishda xato: {e}")


def register_handlers(dp: Dispatcher):
    dp.register_message_handler(start_payment, text="💰 Pul kirimi")
    dp.register_message_handler(process_payment_company, state=NewPayment.select_company)
    dp.register_message_handler(process_payment_amount, state=NewPayment.enter_amount)
    dp.register_callback_query_handler(process_payment_notify_callback, lambda c: c.data and c.data.startswith('pay_notify:'))
