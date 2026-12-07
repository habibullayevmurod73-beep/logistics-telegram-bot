from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InputFile
from utils import data_manager, auth
from utils.report_generator import generate_report_image
from utils.advanced_stats_generator import generate_advanced_stats_image
from keyboards import default as kb
from datetime import datetime
import os

from handlers.extras import check_access as check_user_access


# --- Reports & History ---
async def show_history_menu(message: types.Message):
    if not await check_user_access(message): return
    
    kb_hist = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb_hist.row("📊 Kengaytirilgan Statistika")
    kb_hist.row("📅 Oylik hisobot", "📈 Umumiy hisobot")
    kb_hist.row("🔔 Qarz Eslatmalari", "📥 Excel Yuklash")
    kb_hist.row("↩️ Oxirgi amalni qaytarish (Undo)")
    kb_hist.row("🔙 Bekor qilish")
    await message.answer("Tarix va Hisobotlar bo'limi:", reply_markup=kb_hist)

# --- Kengaytirilgan Statistika (Rasmli) ---
async def process_advanced_stats(message: types.Message):
    user_id = message.from_user.id
    if not await check_user_access(message): return
    
    effective_id = auth.get_effective_user_id(user_id)
    await message.answer("⏳ Statistika tayyorlanmoqda...")
    
    trends = await data_manager.get_monthly_trends(effective_id)
    daily_stats = await data_manager.get_daily_stats(effective_id)
    top_prods = await data_manager.get_top_products(effective_id)
    debtors = await data_manager.get_debtors(effective_id)
    
    try:
        img_buffer = generate_advanced_stats_image(
            trends=trends,
            daily_stats=daily_stats,
            top_products=top_prods,
            debtors=debtors
        )
        
        photo = InputFile(img_buffer, filename=f"statistika_{datetime.now().strftime('%Y_%m_%d')}.png")
        
        caption = (
            f"📊 <b>Kengaytirilgan Statistika</b>\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y')}\n\n"
            f"📦 Bugun savdo: {daily_stats.get('sales', 0):,.0f} so'm\n"
            f"💰 Bugun tushum: {daily_stats.get('payments', 0):,.0f} so'm"
        )
        
        await message.answer_photo(photo, caption=caption, parse_mode="HTML")
        
    except Exception as e:
        await message.answer(f"⚠️ Xatolik: {e}")

# --- Oylik Hisobot: Oy kiritish ---
async def process_monthly_report(message: types.Message):
    user_id = message.from_user.id
    if not await check_user_access(message): return
    
    await message.answer(
        "📅 Qaysi oy uchun hisobot kerak?\n\n"
        "Oy va yilni kiriting:\n"
        "Masalan: <b>02.2026</b>",
        parse_mode="HTML",
        reply_markup=kb.cancel_keyboard()
    )
    from aiogram.dispatcher import FSMContext as _FSMContext
    state = Dispatcher.get_current().current_state()
    await state.set_state("monthly_report_month")

async def process_monthly_report_month(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    text = message.text.strip()
    
    MONTH_NAMES_UZ = {
        1: "Yanvar", 2: "Fevral", 3: "Mart", 4: "Aprel",
        5: "May", 6: "Iyun", 7: "Iyul", 8: "Avgust",
        9: "Sentabr", 10: "Oktabr", 11: "Noyabr", 12: "Dekabr"
    }
    
    try:
        parts = text.split(".")
        if len(parts) != 2:
            await message.answer("⚠️ Noto'g'ri format. Masalan: <b>02.2026</b>", parse_mode="HTML")
            return
        month_num = int(parts[0])
        year = int(parts[1])
        if month_num < 1 or month_num > 12:
            await message.answer("⚠️ Oy 01 dan 12 gacha bo'lishi kerak.")
            return
        if year < 2020 or year > datetime.now().year + 5:
            await message.answer("⚠️ Yil noto'g'ri kiritildi.")
            return
    except ValueError:
        await message.answer("⚠️ Noto'g'ri format. Masalan: <b>02.2026</b>", parse_mode="HTML")
        return
    
    month_key = f"{year}-{month_num:02d}"
    month_name = f"{MONTH_NAMES_UZ[month_num]} {year}"
    
    await message.answer("⏳ Hisobot tayyorlanmoqda...")
    
    stats = await data_manager.get_monthly_stats(effective_id, month_key=month_key)
    
    if not stats.get('companies'):
        await message.answer(f"📭 {month_name} uchun ma'lumot topilmadi.", reply_markup=kb.main_menu(role))
        await state.finish()
        return
    
    try:
        img_buffer = generate_report_image(
            title=f"OYLIK HISOBOT — {month_name}",
            stats_data=stats,
            report_type="monthly"
        )
        
        photo = InputFile(img_buffer, filename=f"oylik_hisobot_{month_key}.png")
        
        caption = (
            f"📅 <b>Oylik Hisobot — {month_name}</b>\n\n"
            f"📦 Savdo: {stats['total_sales']:,.0f} so'm\n"
            f"💰 Tushum: {stats['total_payments']:,.0f} so'm\n"
            f"🏢 Firmalar: {len(stats['companies'])} ta"
        )
        
        await message.answer_photo(photo, caption=caption, parse_mode="HTML", reply_markup=kb.main_menu(role))
        
    except Exception as e:
        await message.answer(f"⚠️ Xatolik: {e}", reply_markup=kb.main_menu(role))
    
    await state.finish()

# --- Umumiy Hisobot (Rasm) ---
async def process_overall_report(message: types.Message):
    user_id = message.from_user.id
    if not await check_user_access(message): return
    
    effective_id = auth.get_effective_user_id(user_id)
    await message.answer("⏳ Umumiy hisobot tayyorlanmoqda...")
    
    stats = await data_manager.get_overall_stats(effective_id)
    
    if not stats.get('companies'):
        await message.answer("📭 Ma'lumot topilmadi.")
        return
    
    try:
        img_buffer = generate_report_image(
            title="UMUMIY HISOBOT",
            stats_data=stats,
            report_type="overall"
        )
        
        photo = InputFile(img_buffer, filename=f"umumiy_hisobot_{datetime.now().strftime('%Y_%m_%d')}.png")
        
        total_balance = stats['total_sales'] - stats['total_payments']
        caption = (
            f"📈 <b>Umumiy Hisobot</b>\n\n"
            f"📦 Savdo: {stats['total_sales']:,.0f} so'm\n"
            f"💰 Tushum: {stats['total_payments']:,.0f} so'm\n"
            f"🏦 Qarz: {total_balance:,.0f} so'm\n"
            f"🏢 Firmalar: {len(stats['companies'])} ta"
        )
        
        await message.answer_photo(photo, caption=caption, parse_mode="HTML")
        
    except Exception as e:
        await message.answer(f"⚠️ Xatolik: {e}")

# --- Undo ---
async def process_undo(message: types.Message):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    kb_comp = kb.get_companies_keyboard(companies)
    await message.answer("Qaysi firmaning oxirgi amalini o'chiramiz?", reply_markup=kb_comp)
    await Dispatcher.get_current().current_state().set_state("undo_company")

async def process_undo_confirm(message: types.Message, state: FSMContext):
    company = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    role = "worker" if auth.is_worker(user_id) else "boss"
    if await data_manager.delete_last_transaction(effective_id, company):
        await message.answer(f"✅ {company} uchun oxirgi amal o'chirildi.", reply_markup=kb.main_menu(role))
    else:
        await message.answer("⚠️ Topilmadi yoki o'chirish mumkin emas.", reply_markup=kb.main_menu(role))
    await state.finish()

# --- Download Excel ---
async def process_download_report(message: types.Message):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    kb_comp = kb.get_companies_keyboard(companies)
    await message.answer("Qaysi firmaning hisobotini yuklaysiz?", reply_markup=kb_comp)
    await Dispatcher.get_current().current_state().set_state("download_company")

async def process_download_confirm(message: types.Message, state: FSMContext):
    company = message.text
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    file_path = data_manager.get_excel_file(effective_id, company)
    
    if os.path.exists(file_path):
        await message.answer_document(types.InputFile(file_path), caption=f"📊 {company} hisoboti")
    else:
        await message.answer("Fayl topilmadi.")
    await state.finish()

# --- Debt Reminders ---
async def process_debt_reminders(message: types.Message):
    user_id = message.from_user.id
    if not await check_user_access(message): return
    
    effective_id = auth.get_effective_user_id(user_id)
    debtors = await data_manager.get_debtors(effective_id)
    if not debtors:
        await message.answer("Qarzdorlar yo'q.")
        return
        
    kb_debt = types.InlineKeyboardMarkup()
    for comp, balance in debtors:
        kb_debt.add(types.InlineKeyboardButton(f"🔔 {comp} ({balance:,.0f})", callback_data=f"remind:{comp}"))
    
    await message.answer("Qaysi mijozga eslatma yuboramiz?", reply_markup=kb_debt)

async def on_send_reminder(call: types.CallbackQuery):
    company = call.data.split(":")[1]
    user_id = call.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    _, _, balance = await data_manager.get_balance(effective_id, company)
    company_id = data_manager.get_company_id(effective_id, company)
    
    if company_id:
        try:
            msg_text = (
                f"👋 Assalomu alaykum, <b>{company}</b>!\n\n"
                f"Sizning joriy qarzingiz: <b>{balance:,.0f} UZS</b>.\n"
                f"Iltimos, to'lovni amalga oshirishingizni so'raymiz."
            )
            await call.bot.send_message(company_id, msg_text, parse_mode="HTML")
            await call.message.edit_text(f"✅ {company} ga eslatma yuborildi.")
        except Exception as e:
            await call.message.edit_text(f"⚠️ Xatolik: {e}")
    else:
        await call.message.edit_text(f"⚠️ {company} ga Telegram ulanmagan.")
    await call.answer()

def register_handlers(dp: Dispatcher):
    dp.register_message_handler(show_history_menu, text="📊 Hisobotlar")
    dp.register_message_handler(process_advanced_stats, text="📊 Kengaytirilgan Statistika")
    dp.register_message_handler(process_monthly_report, text="📅 Oylik hisobot")
    dp.register_message_handler(process_monthly_report_month, state="monthly_report_month")
    dp.register_message_handler(process_overall_report, text="📈 Umumiy hisobot")
    dp.register_message_handler(process_debt_reminders, text="🔔 Qarz Eslatmalari")
    dp.register_message_handler(process_undo, text="↩️ Oxirgi amalni qaytarish (Undo)")
    dp.register_message_handler(process_undo_confirm, state="undo_company")
    dp.register_message_handler(process_download_report, text="📥 Excel Yuklash")
    dp.register_message_handler(process_download_confirm, state="download_company")
    dp.register_callback_query_handler(on_send_reminder, text_startswith="remind:")
