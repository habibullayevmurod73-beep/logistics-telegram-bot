"""
Qo'shimcha funksiyalar: Qidiruv, Excel eksport, Ombor qoldiq,
Audit log, Qarz limiti, Firmalar reytingi.
"""
import os
import io
import json
import logging
from datetime import datetime
from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InputFile
from openpyxl import load_workbook, Workbook
from utils import data_manager, auth
from keyboards import default as kb
from states import SearchCompany, ExcelExport, DebtLimit, AktSverka

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
AUDIT_LOG = os.path.join(DATA_DIR, 'audit_log.json')


# ============================================
# ✅ MARKAZIY RUXSAT TEKSHIRUVI
# ============================================
async def check_access(message: types.Message) -> bool:
    """
    Yagona markaziy ruxsat tekshiruvi — barcha handlerlar shu funksiyadan foydalanadi.
    - Omborchi: egasining obunasi aktiv bo'lsa → ruxsat
    - Boss/Admin: obunasi aktiv va muddati o'tmagan bo'lsa → ruxsat
    - Ruxsatsiz foydalanuvchi: to'lov xabari ko'rsatiladi
    """
    from config import CARD_NUMBER, CARD_HOLDER, SUBSCRIPTION_PRICE
    user_id = message.from_user.id

    # Omborchi — egasining ruxsatiga qarab tekshiramiz
    # (check_access ichida rekursiv himoya bor)
    if auth.check_access(user_id):
        return True

    # Ruxsatsiz — to'lov xabarini ko'rsat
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
            types.InlineKeyboardButton(
                "✅ To'lov qildim / Ruxsat so'rash",
                callback_data=f"request_access:{user_id}"
            )
        )
    )
    return False


# ============================================
# 🔔 CROSS-NOTIFICATION (Admin ↔ Omborchi)
# ============================================
async def notify_partners(bot, actor_user_id, message_text):
    """Admin yoki omborchi amal qilganda, hamkorlariga xabar yuborish"""
    try:
        actor_name = f"👤 {actor_user_id}"
        
        # Agar amal qilgan — omborchi bo'lsa → egasiga (boss) xabar berish
        owner_id = auth.get_owner_for_worker(actor_user_id)
        if owner_id:
            # Omborchi amal qildi — bossga xabar
            workers_data = auth.get_workers(owner_id)
            worker_info = workers_data.get(str(actor_user_id), {})
            actor_name = worker_info.get("name", f"Omborchi {actor_user_id}")
            
            try:
                await bot.send_message(
                    owner_id,
                    f"🔔 <b>{actor_name}</b> tomonidan:\n\n{message_text}",
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Notify boss error: {e}")
            
            # Boshqa omborchilarga ham xabar
            for wid, winfo in workers_data.items():
                if int(wid) != actor_user_id:
                    try:
                        await bot.send_message(
                            int(wid),
                            f"🔔 <b>{actor_name}</b> tomonidan:\n\n{message_text}",
                            parse_mode="HTML"
                        )
                    except:
                        pass
        else:
            # Boss amal qildi — barcha omborchilarga xabar
            workers = auth.get_workers(actor_user_id)
            for wid, winfo in workers.items():
                try:
                    await bot.send_message(
                        int(wid),
                        f"🔔 <b>Admin</b> tomonidan:\n\n{message_text}",
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.error(f"Notify worker {wid} error: {e}")
    except Exception as e:
        logger.error(f"notify_partners error: {e}")


# ============================================
# 🔍 FIRMA QIDIRISH
# ============================================
async def start_search(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    await SearchCompany.waiting_query.set()
    await message.answer(
        "🔍 <b>Firma qidirish</b>\n\n"
        "Firma nomining bir qismini yozing:",
        parse_mode="HTML",
        reply_markup=kb.cancel_keyboard()
    )


async def process_search(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    query = message.text.lower().strip()
    
    if query in ["bekor qilish", "❌ bekor qilish"]:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("Bekor qilindi.", reply_markup=kb.main_menu(role))
        await state.finish()
        return
    
    companies = data_manager.get_companies(effective_id)
    results = [c for c in companies if query in c.lower()]
    
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    if not results:
        await message.answer(
            f"🔍 <b>'{message.text}'</b> — hech narsa topilmadi.\n\n"
            f"Boshqa so'z bilan qidiring yoki bekor qiling.",
            parse_mode="HTML"
        )
        return
    
    msg = f"🔍 <b>Natijalar ({len(results)} ta):</b>\n\n"
    for i, comp in enumerate(results, 1):
        kirim, chiqim, balance = await data_manager.get_balance(effective_id, comp)
        status = "🔴" if balance > 0 else ("🟢" if balance < 0 else "⚪")
        msg += f"{status} <b>{i}. {comp}</b>\n"
        msg += f"   Qarz: {balance:,.0f} so'm\n\n"
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.main_menu(role))
    await state.finish()


# ============================================
# 📥 EXCEL EKSPORT
# ============================================

# Sessiyada firmalar listini saqlash (callback_data 64 bayt chegarasi uchun)
_company_lists: dict = {}  # {user_id: [sorted companies]}

PAGE_SIZE = 50  # Bir sahifada max 50 ta firma tugmasi

async def start_export(message: types.Message, page: int = 0):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    
    if not companies:
        await message.answer("Firmalar ro'yxati bo'sh.", reply_markup=kb.main_menu("boss"))
        return
    
    sorted_companies = sorted(companies)
    _company_lists[user_id] = sorted_companies  # Sessiyada saqlash
    
    total = len(sorted_companies)
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    start = page * PAGE_SIZE
    end = min(start + PAGE_SIZE, total)
    page_companies = sorted_companies[start:end]
    
    ikb = types.InlineKeyboardMarkup(row_width=1)
    if page == 0:
        ikb.add(types.InlineKeyboardButton(
            "📊 Barcha firmalar (bitta fayl)", callback_data="export_all"
        ))
    
    for i, comp in enumerate(page_companies):
        real_idx = start + i
        short = comp[:28] if len(comp) > 28 else comp
        ikb.add(types.InlineKeyboardButton(
            f"🏢 {short}", callback_data=f"expf:{real_idx}"
        ))
    
    # Pagination tugmalari
    nav_row = []
    if page > 0:
        nav_row.append(types.InlineKeyboardButton("◀️ Oldingi", callback_data=f"export_page_{page-1}"))
    if page < total_pages - 1:
        nav_row.append(types.InlineKeyboardButton("▶️ Keyingi", callback_data=f"export_page_{page+1}"))
    if nav_row:
        ikb.row(*nav_row)
    
    if total_pages > 1:
        ikb.add(types.InlineKeyboardButton(
            f"📄 {page+1}/{total_pages} sahifa ({total} ta)", callback_data="export_page_info"
        ))
    
    text = (
        f"📥 <b>Excel eksport</b>\n\n"
        f"Jami: {total} ta firma | Sahifa: {page+1}/{total_pages}\n\n"
        "Qaysi firmaning akt sverkasin yuklab olmoqchisiz?"
    )
    
    if isinstance(message, types.CallbackQuery):
        try:
            await message.message.edit_text(text, parse_mode="HTML", reply_markup=ikb)
        except:
            await message.message.answer(text, parse_mode="HTML", reply_markup=ikb)
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=ikb)


async def process_export_callback(call: types.CallbackQuery, state: FSMContext):
    user_id = call.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    
    # MUHIM: period_ callbacklarni bu handler da qayta ishlash MUMKIN EMAS!
    # Aiogram v2 da state='*' handler birinchi ishlaydi — bu tekshiruv shart.
    if call.data.startswith("period_"):
        await call.answer()
        return
    
    await call.answer("⏳ Tayyorlanmoqda...")
    
    # Sahifa navigatsiyasi
    if call.data.startswith("export_page_"):
        suffix = call.data[len("export_page_"):]
        if suffix == "info":
            await call.answer("📄 Hozirgi sahifa", show_alert=False)
            return
        try:
            page = int(suffix)
        except ValueError:
            await call.answer()
            return
        user_id = call.from_user.id
        effective_id = auth.get_effective_user_id(user_id)
        companies = data_manager.get_companies(effective_id)
        sorted_companies = sorted(companies)
        _company_lists[user_id] = sorted_companies
        await start_export(call, page=page)
        return
    
    # expf:INDEX — firma tanlandi → davr menyusi ko'rsatish
    if call.data.startswith("expf:"):
        try:
            idx = int(call.data.split(":")[1])
            companies_list = _company_lists.get(user_id, [])
            if not companies_list:
                companies_list = sorted(data_manager.get_companies(effective_id))
                _company_lists[user_id] = companies_list
            company = companies_list[idx]
        except (ValueError, IndexError):
            await call.message.answer("⚠️ Xatolik. Qaytadan bosing.")
            return
        
        await state.update_data(company=company, effective_id=effective_id)
        await AktSverka.select_period.set()
        
        now = datetime.now()
        this_month = now.strftime("%B %Y")
        last_month_dt = datetime(now.year, now.month - 1, 1) if now.month > 1 else datetime(now.year - 1, 12, 1)
        last_month = last_month_dt.strftime("%B %Y")
        
        ikb2 = types.InlineKeyboardMarkup(row_width=2)
        ikb2.add(
            types.InlineKeyboardButton(f"📅 Bu oy ({this_month})", callback_data="period_this_month"),
            types.InlineKeyboardButton(f"📆 O'tgan oy ({last_month})", callback_data="period_last_month"),
        )
        ikb2.add(
            types.InlineKeyboardButton("🗓 Boshqa davr", callback_data="period_custom"),
            types.InlineKeyboardButton("📋 Barcha vaqt", callback_data="period_all"),
        )
        await call.message.answer(
            f"📋 <b>Akt sverka — {company}</b>\n\n📅 Qaysi davr uchun tayyorlaymiz?",
            parse_mode="HTML",
            reply_markup=ikb2
        )
        return
    
    if call.data == "export_all":
        # Barcha firmalarni bitta Excelga — barcha firmalar (silent skip yo'q)
        companies = data_manager.get_companies(effective_id)
        wb = Workbook()
        ws = wb.active
        ws.title = "Barcha firmalar"
        ws.append(["Firma", "Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
        
        for company in sorted(companies):
            file_path = os.path.join(DATA_DIR, str(effective_id), company, 'transactions.xlsx')
            if not os.path.exists(file_path):
                continue
            try:
                src_wb = load_workbook(file_path, data_only=True)
                src_ws = src_wb.active
                for row in src_ws.iter_rows(min_row=2, values_only=True):
                    if row and row[0]:
                        ws.append([company] + list(row))
                src_wb.close()
            except:
                continue
        
        # Summary sheet
        ws2 = wb.create_sheet("Qarzlar")
        ws2.append(["Firma", "Yuk", "To'lov", "Qarz"])
        for company in sorted(companies):
            kirim, chiqim, balance = await data_manager.get_balance(effective_id, company)
            ws2.append([company, chiqim, kirim, balance])
        
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        
        doc = InputFile(buf, filename=f"barcha_firmalar_{datetime.now().strftime('%Y_%m_%d')}.xlsx")
        await call.message.answer_document(doc, caption=f"📥 Barcha firmalar eksport qilindi ({len(companies)} ta).")
        return


async def process_akt_period_callback(call: types.CallbackQuery, state: FSMContext):
    """Davr inline tugmasini qayta ishlash"""
    from states import AktSverka
    
    user_data = await state.get_data()
    company = user_data.get('company', '')
    effective_id = user_data.get('effective_id', call.from_user.id)
    
    await call.answer()
    
    # Firma nomi yo'q bo'lsa — xato
    if not company:
        await state.finish()
        await call.message.answer(
            "⚠️ Xatolik: firma tanlanmagan. Qaytadan boshlang.",
            reply_markup=kb.main_menu("boss")
        )
        return
    
    now = datetime.now()
    date_from = None
    date_to = None
    period_label = "Barcha vaqt"
    
    if call.data == "period_this_month":
        date_from = datetime(now.year, now.month, 1)
        date_to = now
        period_label = now.strftime("%B %Y")
    
    elif call.data == "period_last_month":
        if now.month > 1:
            date_from = datetime(now.year, now.month - 1, 1)
            date_to = datetime(now.year, now.month, 1)
        else:
            date_from = datetime(now.year - 1, 12, 1)
            date_to = datetime(now.year, 1, 1)
        period_label = date_from.strftime("%B %Y")
    
    elif call.data == "period_custom":
        # Foydalanuvchi sana kiritadi
        await AktSverka.enter_date_from.set()
        await call.message.answer(
            "📅 <b>Boshlanish sanasini kiriting:</b>\n"
            "Format: <code>DD.MM.YYYY</code>\n"
            "Misol: <code>01.02.2026</code>",
            parse_mode="HTML",
            reply_markup=kb.cancel_keyboard()
        )
        return
    
    elif call.data == "period_all":
        date_from = None
        date_to = None
        period_label = "Barcha vaqt"
    
    await state.finish()
    await call.message.answer(f"⏳ {company} uchun akt sverka tayyorlanmoqda...")
    await _generate_and_send_akt(call.message, effective_id, company, date_from, date_to, period_label)


async def process_akt_date_from(message: types.Message, state: FSMContext):
    """Boshlanish sanasi kiritildi"""
    from states import AktSverka
    
    text = message.text.strip()
    if text in ["❌ Bekor qilish", "Bekor qilish"]:
        await state.finish()
        await message.answer("Bekor qilindi.", reply_markup=kb.main_menu("boss"))
        return
    
    try:
        date_from = datetime.strptime(text, "%d.%m.%Y")
        await state.update_data(date_from=text)
        await AktSverka.enter_date_to.set()
        await message.answer(
            "📅 <b>Tugash sanasini kiriting:</b>\n"
            "Format: <code>DD.MM.YYYY</code>\n"
            "Misol: <code>28.02.2026</code>",
            parse_mode="HTML",
            reply_markup=kb.cancel_keyboard()
        )
    except ValueError:
        await message.answer("⚠️ Noto'g'ri format. Iltimos DD.MM.YYYY formatida kiriting.\nMisol: 01.02.2026")


async def process_akt_date_to(message: types.Message, state: FSMContext):
    """Tugash sanasi kiritildi"""
    text = message.text.strip()
    if text in ["❌ Bekor qilish", "Bekor qilish"]:
        await state.finish()
        await message.answer("Bekor qilindi.", reply_markup=kb.main_menu("boss"))
        return
    
    try:
        date_to = datetime.strptime(text, "%d.%m.%Y")
        user_data = await state.get_data()
        date_from = datetime.strptime(user_data['date_from'], "%d.%m.%Y")
        company = user_data['company']
        effective_id = user_data.get('effective_id', message.from_user.id)
        period_label = f"{date_from.strftime('%d.%m.%Y')} — {date_to.strftime('%d.%m.%Y')}"
        
        await state.finish()
        await _generate_and_send_akt(message, effective_id, company, date_from, date_to, period_label)
    except ValueError:
        await message.answer("⚠️ Noto'g'ri format. Iltimos DD.MM.YYYY formatida kiriting.\nMisol: 28.02.2026")
    except KeyError:
        await state.finish()
        await message.answer("Xatolik yuz berdi. Qaytadan boshlang.", reply_markup=kb.main_menu("boss"))


async def _generate_and_send_akt(message_or_obj, effective_id, company, date_from, date_to, period_label):
    """Akt sverka yaratish va yuborish — ichki yordamchi funksiya"""
    from utils.akt_sverka import generate_akt_sverka
    from config import CARD_HOLDER
    import traceback
    
    # message yoki Message-like obyekt (call.message)
    send_fn = message_or_obj
    
    try:
        if not company:
            await send_fn.answer("⚠️ Firma nomi ko'rsatilmagan.", reply_markup=kb.main_menu("boss"))
            return
        
        kirim, chiqim, balance = await data_manager.get_balance(effective_id, company)
        transactions = await data_manager.get_transactions(effective_id, company, last_n=None)
        
        if not transactions:
            await send_fn.answer(
                f"⚠️ {company} uchun ma'lumot topilmadi.",
                reply_markup=kb.main_menu("boss")
            )
            return
        
        owner_name = CARD_HOLDER if CARD_HOLDER else "Korxona"
        
        buf, stats = generate_akt_sverka(
            company_name=company,
            transactions=transactions,
            balance_data=(kirim, chiqim, balance),
            owner_name=owner_name,
            date_from=date_from,
            date_to=date_to
        )
        
        now = datetime.now()
        # Fayl nomidagi noto'g'ri belgilarni tozalash
        safe_company = company.replace('/', '_').replace('\\', '_').replace(':', '_')
        doc = InputFile(buf, filename=f"Akt_{safe_company[:30]}_{now.strftime('%Y_%m_%d')}.xlsx")
        
        caption = (
            f"📋 <b>Akt sverka — {company}</b>\n"
            f"📅 Davr: {period_label}\n"
            f"📦 Yuk: {stats['total_yuk']:,.0f} so'm\n"
            f"💰 To'lov: {stats['total_tolov']:,.0f} so'm\n"
            f"📊 Qarz: {stats['yakuniy_qoldiq']:,.0f} so'm"
        )
        await send_fn.answer_document(doc, caption=caption, parse_mode="HTML")
    
    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"Akt sverka xatosi [{company}]: {e}\n{tb}")
        await send_fn.answer(
            f"❌ Xatolik: {type(e).__name__}: {e}\n\nLog ga yozildi.",
            reply_markup=kb.main_menu("boss")
        )




# ============================================
# 📦 OMBOR QOLDIQ NAZORATI
# ============================================
def get_inventory(user_id):
    """Barcha mahsulotlar bo'yicha kirim/chiqim/qoldiq"""
    effective_id = auth.get_effective_user_id(user_id)
    user_path = os.path.join(DATA_DIR, str(effective_id))
    
    if not os.path.exists(user_path):
        return {}
    
    inventory = {}  # {product_name: {'in': 0, 'out': 0}}
    
    companies = [d for d in os.listdir(user_path) 
                 if os.path.isdir(os.path.join(user_path, d)) and not d.startswith('.')]
    
    for company in companies:
        file_path = os.path.join(user_path, company, 'transactions.xlsx')
        if not os.path.exists(file_path):
            continue
        try:
            wb = load_workbook(file_path, data_only=True)
            ws = wb.active
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]:
                    continue
                product = str(row[2] or "").strip()
                if not product or product == "Boshlang'ich qarz":
                    continue
                
                count = float(str(row[3] or 0).replace(',', '').replace(' ', ''))
                
                if product not in inventory:
                    inventory[product] = {'out': 0}
                
                if row[1] == "Yuk" and str(row[2] or "").strip() != "Boshlang'ich qarz":
                    inventory[product]['out'] += count
            wb.close()
        except:
            continue
    
    return inventory


async def show_inventory(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    inventory = get_inventory(user_id)
    
    if not inventory:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("📦 Ombor ma'lumotlari topilmadi.", reply_markup=kb.main_menu(role))
        return
    
    msg = "📦 <b>Ombor holati:</b>\n\n"
    
    sorted_inv = sorted(inventory.items(), key=lambda x: x[1]['out'], reverse=True)
    
    for i, (product, data) in enumerate(sorted_inv, 1):
        out_count = data['out']
        msg += f"<b>{i}. {product}</b>\n"
        msg += f"   📤 Chiqim: {out_count:,.0f}\n\n"
    
    msg += f"━━━━━━━━━━━━━━━━━━\n"
    msg += f"📊 Jami mahsulotlar: {len(inventory)} ta\n"
    msg += f"🕐 {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    
    role = "worker" if auth.is_worker(user_id) else "boss"
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.main_menu(role))


# ============================================
# 📝 AUDIT LOG
# ============================================
def log_action(user_id, action, details=""):
    """Har bir amalni logga yozish"""
    try:
        logs = []
        if os.path.exists(AUDIT_LOG):
            with open(AUDIT_LOG, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        
        logs.append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'user_id': user_id,
            'action': action,
            'details': details
        })
        
        # Faqat oxirgi 5000 ta log saqlash
        if len(logs) > 5000:
            logs = logs[-5000:]
        
        with open(AUDIT_LOG, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=1)
    except Exception as e:
        logger.error(f"Audit log xatosi: {e}")


async def show_audit_log(message: types.Message):
    """Oxirgi 20 ta amalni ko'rsatish"""
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    if not os.path.exists(AUDIT_LOG):
        await message.answer("📝 Audit log bo'sh.", reply_markup=kb.main_menu("boss"))
        return
    
    try:
        with open(AUDIT_LOG, 'r', encoding='utf-8') as f:
            logs = json.load(f)
    except:
        await message.answer("📝 Audit log bo'sh.", reply_markup=kb.main_menu("boss"))
        return
    
    recent = logs[-20:]
    recent.reverse()
    
    msg = "📝 <b>Audit Log (oxirgi 20 ta):</b>\n\n"
    for log in recent:
        msg += f"🕐 {log['timestamp']}\n"
        msg += f"👤 {log['user_id']} | {log['action']}\n"
        if log.get('details'):
            msg += f"📋 {log['details']}\n"
        msg += "\n"
    
    await message.answer(msg, parse_mode="HTML", reply_markup=kb.main_menu("boss"))


# ============================================
# ⚠️ QARZ LIMITI
# ============================================
def get_debt_limit(user_id, company):
    """Firma qarz limitini olish"""
    config_path = os.path.join(DATA_DIR, str(user_id), company, 'config.json')
    if not os.path.exists(config_path):
        return None
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
            return config.get('debt_limit')
    except:
        return None


def set_debt_limit(user_id, company, limit):
    """Firma qarz limitini belgilash"""
    config_path = os.path.join(DATA_DIR, str(user_id), company, 'config.json')
    config = {}
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
        except:
            pass
    
    config['debt_limit'] = limit
    with open(config_path, 'w') as f:
        json.dump(config, f)
    return True


async def check_debt_limit(bot, user_id, company, balance):
    """Qarz limitini tekshirish va ogohlantirish"""
    limit = get_debt_limit(user_id, company)
    if limit and balance > limit:
        try:
            await bot.send_message(
                user_id,
                f"⚠️ <b>Qarz limiti oshdi!</b>\n\n"
                f"🏢 {company}\n"
                f"📊 Joriy qarz: {balance:,.0f} so'm\n"
                f"🚫 Limit: {limit:,.0f} so'm\n"
                f"📈 Oshib ketdi: {balance - limit:,.0f} so'm",
                parse_mode="HTML"
            )
        except:
            pass


async def start_set_debt_limit(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    if not companies:
        await message.answer("Firmalar ro'yxati bo'sh.", reply_markup=kb.main_menu("boss"))
        return
    
    await DebtLimit.select_company.set()
    await message.answer(
        "⚠️ <b>Qarz limiti belgilash</b>\n\n"
        "Firmani tanlang:",
        parse_mode="HTML",
        reply_markup=kb.get_companies_keyboard(companies)
    )


async def process_debt_limit_company(message: types.Message, state: FSMContext):
    await state.update_data(company=message.text)
    
    user_id = message.from_user.id
    effective_id = auth.get_effective_user_id(user_id)
    current_limit = get_debt_limit(effective_id, message.text)
    
    hint = ""
    if current_limit:
        hint = f"\n\nHozirgi limit: {current_limit:,.0f} so'm"
    
    await DebtLimit.enter_limit.set()
    await message.answer(
        f"💰 <b>{message.text}</b> uchun qarz limitini kiriting (so'mda):{hint}\n\n"
        f"0 kiritsangiz, limit o'chiriladi.",
        parse_mode="HTML",
        reply_markup=kb.cancel_keyboard()
    )


async def process_debt_limit_value(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    try:
        amount = float(message.text.replace(" ", "").replace(",", ""))
        data = await state.get_data()
        company = data['company']
        
        if amount == 0:
            set_debt_limit(user_id, company, None)
            await message.answer(
                f"✅ {company} uchun qarz limiti o'chirildi.",
                reply_markup=kb.main_menu("boss")
            )
        else:
            set_debt_limit(user_id, company, amount)
            await message.answer(
                f"✅ {company} uchun qarz limiti: {amount:,.0f} so'm",
                reply_markup=kb.main_menu("boss")
            )
        
        log_action(user_id, "Qarz limiti", f"{company}: {amount:,.0f}")
        await state.finish()
    except ValueError:
        await message.answer("Raqam kiriting.")


# ============================================
# 🏆 FIRMALAR REYTINGI
# ============================================
async def show_company_ranking(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    effective_id = auth.get_effective_user_id(user_id)
    companies = data_manager.get_companies(effective_id)
    
    if not companies:
        role = "worker" if auth.is_worker(user_id) else "boss"
        await message.answer("Firmalar topilmadi.", reply_markup=kb.main_menu(role))
        return
    
    company_data = []
    for comp in companies:
        kirim, chiqim, balance = await data_manager.get_balance(effective_id, comp)
        company_data.append({
            'name': comp,
            'sales': chiqim,
            'payments': kirim,
            'balance': balance
        })
    
    # Top sotib oluvchilar
    top_buyers = sorted(company_data, key=lambda x: x['sales'], reverse=True)[:5]
    # Top qarzdorlar
    top_debtors = sorted([c for c in company_data if c['balance'] > 0], 
                        key=lambda x: x['balance'], reverse=True)[:5]
    # Top to'lovchilar
    top_payers = sorted(company_data, key=lambda x: x['payments'], reverse=True)[:5]
    
    role = "worker" if auth.is_worker(user_id) else "boss"
    
    try:
        from utils.ranking_image_generator import generate_ranking_image
        img_buf = generate_ranking_image(top_buyers, top_debtors, top_payers)
        photo = InputFile(img_buf, filename="reyting.png")
        await message.answer_photo(photo, caption="🏆 Firmalar reytingi", reply_markup=kb.main_menu(role))
    except Exception as e:
        await message.answer(f"⚠️ Rasm xatosi: {e}", reply_markup=kb.main_menu(role))


# ============================================
# 💾 EXCEL BACKUP VA TIKLASH
# ============================================
BACKUP_DIR = os.path.join(os.path.dirname(__file__), '..', 'backups')


def _create_backup_excel_sync(effective_id, companies, balances):
    """Backup Excel fayl yaratish (sync)"""
    wb = Workbook()
    ws_all = wb.active
    ws_all.title = "Tranzaksiyalar"
    ws_all.append(["Firma", "Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
    
    for company in sorted(companies):
        file_path = os.path.join(DATA_DIR, str(effective_id), company, 'transactions.xlsx')
        if not os.path.exists(file_path):
            continue
        try:
            src_wb = load_workbook(file_path, data_only=True)
            src_ws = src_wb.active
            for row in src_ws.iter_rows(min_row=2, values_only=True):
                if row and row[0]:
                    ws_all.append([company] + list(row))
            src_wb.close()
        except:
            continue
    
    ws_cfg = wb.create_sheet("Firmalar")
    ws_cfg.append(["Firma", "Telegram_ID", "Telefon", "Qarz_limiti"])
    for company in sorted(companies):
        config_path = os.path.join(DATA_DIR, str(effective_id), company, 'config.json')
        tg_id, phone, limit = "", "", ""
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    cfg = json.load(f)
                    tg_id = cfg.get('telegram_id', '')
                    phone = cfg.get('phone', '')
                    limit = cfg.get('debt_limit', '')
            except:
                pass
        ws_cfg.append([company, tg_id, phone, limit])
    
    ws_debt = wb.create_sheet("Qarzlar")
    ws_debt.append(["Firma", "Yuk", "To'lov", "Qarz"])
    for company in sorted(companies):
        if company in balances:
            kirim, chiqim, balance = balances[company]
            ws_debt.append([company, chiqim, kirim, balance])
    
    ws_prod = wb.create_sheet("Mahsulotlar")
    ws_prod.append(["Nomi", "Narxi", "Birlik"])
    try:
        products = data_manager.get_products(effective_id)
        for name, info in products.items():
            ws_prod.append([name, info.get('price', 0), info.get('unit', 'dona')])
    except:
        pass
    
    return wb


def _cleanup_old_backups(keep_days=7):
    if not os.path.exists(BACKUP_DIR):
        return
    now = datetime.now()
    for f in os.listdir(BACKUP_DIR):
        if f.endswith('.xlsx'):
            fpath = os.path.join(BACKUP_DIR, f)
            mtime = datetime.fromtimestamp(os.path.getmtime(fpath))
            if (now - mtime).days > keep_days:
                os.remove(fpath)


def _get_local_backups():
    if not os.path.exists(BACKUP_DIR):
        return []
    files = []
    for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if f.endswith('.xlsx') and f.startswith('backup_'):
            fpath = os.path.join(BACKUP_DIR, f)
            size_kb = round(os.path.getsize(fpath) / 1024, 1)
            files.append({'name': f, 'path': fpath, 'size_kb': size_kb})
    return files


async def _restore_from_workbook(effective_id, wb):
    """Workbook dan ma'lumotlarni tiklash.
    MUHIM: Avval mavjud barcha ma'lumotlar o'chiriladi, keyin yangilari tiklanadi!
    Bu backup + eski ma'lumotlar aralashishining oldini oladi.
    """
    # ========================
    # 1-QADAM: Eski ma'lumotlarni o'chirish
    # ========================
    await data_manager.reset_data(effective_id)
    
    restored_companies = set()
    restored_transactions = 0
    
    if "Firmalar" in wb.sheetnames:
        ws_cfg = wb["Firmalar"]
        for row in ws_cfg.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            company = str(row[0]).strip()
            if not company:
                continue
            # telegram_id xavfsiz konversiya
            tg_id = row[1] if row[1] else None
            if tg_id is not None:
                try:
                    tg_id = int(str(tg_id).strip())
                except:
                    tg_id = None
            phone = str(row[2]).strip() if row[2] else ""
            await data_manager.create_company(effective_id, company, tg_id, phone)
            if len(row) > 3 and row[3]:
                set_debt_limit(effective_id, company, row[3])
            restored_companies.add(company)
    
    if "Tranzaksiyalar" in wb.sheetnames:
        ws_trx = wb["Tranzaksiyalar"]
        for row in ws_trx.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            company = str(row[0]).strip()
            if not company:
                continue
            restored_companies.add(company)
            tur = str(row[2] or "Yuk")
            mahsulot = str(row[3] or "")
            try:
                soni = float(str(row[4] or 0).replace(',', '').replace(' ', ''))
            except:
                soni = 0
            try:
                narxi = float(str(row[5] or 0).replace(',', '').replace(' ', ''))
            except:
                narxi = 0
            try:
                jami = float(str(row[6] or 0).replace(',', '').replace(' ', ''))
            except:
                jami = 0
            # Original sanani saqlash (row[1] — backup Excelda Sana ustuni)
            original_date = str(row[1]).strip() if row[1] else None
            izoh = str(row[7] or '') if len(row) > 7 else ''
            await data_manager.add_transaction(
                effective_id, company, tur, mahsulot, soni, narxi, jami,
                comment=izoh, custom_date=original_date
            )
            restored_transactions += 1
    
    if "Mahsulotlar" in wb.sheetnames:
        ws_prod = wb["Mahsulotlar"]
        for row in ws_prod.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            name = str(row[0])
            try:
                price = float(str(row[1] or 0).replace(',', '').replace(' ', ''))
            except:
                price = 0
            unit = str(row[2] or 'dona')
            data_manager.add_product(effective_id, name, price, unit)
    
    return {'companies': len(restored_companies), 'transactions': restored_transactions}


async def manual_backup(message: types.Message):
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    await message.answer("⏳ Backup tayyorlanmoqda...")
    
    try:
        effective_id = auth.get_effective_user_id(user_id)
        companies = data_manager.get_companies(effective_id)
        
        if not companies:
            await message.answer("Ma'lumot yo'q.", reply_markup=kb.main_menu("boss"))
            return
        
        balances = {}
        for company in companies:
            kirim, chiqim, balance = await data_manager.get_balance(effective_id, company)
            balances[company] = (kirim, chiqim, balance)
        
        wb = _create_backup_excel_sync(effective_id, companies, balances)
        
        os.makedirs(BACKUP_DIR, exist_ok=True)
        date_str = datetime.now().strftime('%Y-%m-%d_%H-%M')
        filename = f"backup_{date_str}.xlsx"
        filepath = os.path.join(BACKUP_DIR, filename)
        wb.save(filepath)
        
        _cleanup_old_backups()
        
        doc = InputFile(filepath, filename=filename)
        backup_list = _get_local_backups()
        
        await message.answer_document(
            doc,
            caption=(
                f"✅ <b>Backup saqlandi!</b>\n\n"
                f"📁 {filename}\n"
                f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
                f"🏢 {len(companies)} ta firma\n"
                f"💾 Jami backuplar: {len(backup_list)} ta\n\n"
                f"💡 <i>Tiklash: /restore yoki shu faylni botga yuboring</i>"
            ),
            parse_mode="HTML"
        )
        
        log_action(user_id, "Backup", f"{len(companies)} ta firma — {filename}")
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}", reply_markup=kb.main_menu("boss"))


async def show_restore_menu(message: types.Message):
    """Mavjud backuplardan tiklash"""
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        await message.answer("Sizga ruxsat berilmagan.")
        return
    
    backups = _get_local_backups()
    if not backups:
        await message.answer(
            "💾 Backup topilmadi.\nAvval 💾 Backup bosib backup yarating.",
            reply_markup=kb.main_menu("boss")
        )
        return
    
    ikb = types.InlineKeyboardMarkup(row_width=1)
    for b in backups[:10]:
        name = b['name'].replace('backup_', '').replace('.xlsx', '')
        ikb.add(types.InlineKeyboardButton(
            f"📦 {name} ({b['size_kb']} KB)",
            callback_data=f"restore_{b['name']}"
        ))
    
    await message.answer(
        f"♻️ <b>Backupdan tiklash</b>\n\n"
        f"💾 {len(backups)} ta backup mavjud.\n"
        f"Qaysi biridan tiklaymiz?",
        parse_mode="HTML",
        reply_markup=ikb
    )


async def process_restore_callback(call: types.CallbackQuery):
    """Inline tugmadan tanlangan backupni tiklash"""
    user_id = call.from_user.id
    if not auth.check_access(user_id):
        await call.answer("Ruxsat yo'q.")
        return
    
    filename = call.data.replace("restore_", "")
    filepath = os.path.join(BACKUP_DIR, filename)
    
    if not os.path.exists(filepath):
        await call.answer("Fayl topilmadi!")
        return
    
    await call.answer("⏳ Tiklanmoqda...")
    await call.message.answer("⏳ Ma'lumotlar tiklanmoqda...")
    
    try:
        effective_id = auth.get_effective_user_id(user_id)
        wb = load_workbook(filepath, data_only=True)
        result = await _restore_from_workbook(effective_id, wb)
        wb.close()
        
        log_action(user_id, "Tiklash", f"{filename} — {result['companies']} firma")
        
        await call.message.answer(
            f"✅ <b>Ma'lumotlar tiklandi!</b>\n\n"
            f"📁 {filename}\n"
            f"🏢 Firmalar: {result['companies']} ta\n"
            f"📝 Tranzaksiyalar: {result['transactions']} ta\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            parse_mode="HTML",
            reply_markup=kb.main_menu("boss")
        )
    except Exception as e:
        await call.message.answer(f"❌ Tiklash xatosi: {e}", reply_markup=kb.main_menu("boss"))


async def restore_from_excel(message: types.Message):
    """Telegramdan yuborilgan backup faylni tiklash"""
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        return
    
    doc = message.document
    if not doc.file_name.endswith('.xlsx') or not doc.file_name.startswith('backup_'):
        return
    
    await message.answer("⏳ Ma'lumotlar tiklanmoqda...")
    
    try:
        effective_id = auth.get_effective_user_id(user_id)
        file_info = await message.bot.get_file(doc.file_id)
        file_bytes = await message.bot.download_file(file_info.file_path)
        
        wb = load_workbook(io.BytesIO(file_bytes.read()), data_only=True)
        result = await _restore_from_workbook(effective_id, wb)
        wb.close()
        
        log_action(user_id, "Tiklash", f"{doc.file_name} — {result['companies']} firma")
        
        await message.answer(
            f"✅ <b>Ma'lumotlar tiklandi!</b>\n\n"
            f"🏢 Firmalar: {result['companies']} ta\n"
            f"📝 Tranzaksiyalar: {result['transactions']} ta\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            parse_mode="HTML",
            reply_markup=kb.main_menu("boss")
        )
    except Exception as e:
        await message.answer(f"❌ Tiklash xatosi: {e}", reply_markup=kb.main_menu("boss"))


# ============================================
# HANDLER REGISTRATIONS
# ============================================
def register_handlers(dp: Dispatcher):
    # Qidiruv
    dp.register_message_handler(start_search, text="🔍 Qidirish")
    dp.register_message_handler(process_search, state=SearchCompany.waiting_query)
    
    # Excel eksport
    dp.register_message_handler(start_export, text="📥 Yuklab olish")
    dp.register_callback_query_handler(
        process_export_callback,
        lambda c: c.data.startswith("export_") or c.data.startswith("expf:"),
        state="*"
    )
    
    # Akt sverka — davr tanlash
    dp.register_callback_query_handler(
        process_akt_period_callback,
        lambda c: c.data.startswith("period_"),
        state=AktSverka.select_period
    )
    dp.register_message_handler(process_akt_date_from, state=AktSverka.enter_date_from)
    dp.register_message_handler(process_akt_date_to, state=AktSverka.enter_date_to)
    
    # Ombor
    dp.register_message_handler(show_inventory, text="📦 Ombor qoldiq")
    
    # Reyting
    dp.register_message_handler(show_company_ranking, text="🏆 Reyting")
    
    # Audit log
    dp.register_message_handler(show_audit_log, text="📝 Audit log")
    
    # Backup va tiklash
    dp.register_message_handler(manual_backup, text="💾 Backup")
    dp.register_message_handler(show_restore_menu, commands=['restore'])
    dp.register_callback_query_handler(process_restore_callback, lambda c: c.data.startswith("restore_"))
    dp.register_message_handler(restore_from_excel, content_types=['document'])
    
    # Qarz limiti
    dp.register_message_handler(start_set_debt_limit, text="⚠️ Qarz limiti")
    dp.register_message_handler(process_debt_limit_company, state=DebtLimit.select_company)
    dp.register_message_handler(process_debt_limit_value, state=DebtLimit.enter_limit)
    

