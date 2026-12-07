"""
Qarz eslatma tizimi — har kuni avtomatik tekshirib,
oxirgi yuk yozilgan kundan 10+ kun o'tgan va qarzi bor firmalarga
Telegram orqali eslatma yuboradi.
"""
import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from openpyxl import load_workbook

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
# Eslatma yuborilganlarni saqlash
REMINDER_LOG = os.path.join(DATA_DIR, 'reminder_log.json')


def _load_reminder_log():
    if os.path.exists(REMINDER_LOG):
        try:
            with open(REMINDER_LOG, 'r') as f:
                return json.load(f)
        except:
            pass
    return {}


def _save_reminder_log(log_data):
    with open(REMINDER_LOG, 'w') as f:
        json.dump(log_data, f, indent=2)


def _get_last_shipment_date(user_id, company):
    """Firmaning oxirgi Yuk tranzaksiyasi sanasini qaytaradi"""
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return None
    
    try:
        wb = load_workbook(file_path, data_only=True)
        ws = wb.active
        
        last_date = None
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            # row[1] = tur (Yuk/To'lov)
            if row[1] == "Yuk":
                date_val = row[0]
                if isinstance(date_val, datetime):
                    last_date = date_val
                elif isinstance(date_val, str):
                    try:
                        last_date = datetime.strptime(date_val.strip()[:16], "%Y-%m-%d %H:%M")
                    except:
                        try:
                            last_date = datetime.strptime(date_val.strip()[:10], "%Y-%m-%d")
                        except:
                            pass
        wb.close()
        return last_date
    except Exception as e:
        logger.error(f"Xatolik: {company} oxirgi sana: {e}")
        return None


def _get_company_config(user_id, company):
    """Firma config.json dan telegram_id va phone olish"""
    config_path = os.path.join(DATA_DIR, str(user_id), company, 'config.json')
    if not os.path.exists(config_path):
        return None
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except:
        return None


def _get_balance(user_id, company):
    """Firma balansini qaytaradi"""
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return 0, 0, 0
    
    try:
        wb = load_workbook(file_path, data_only=True)
        ws = wb.active
        
        kirim = 0
        chiqim = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            total = float(str(row[5] or 0).replace(',', '').replace(' ', ''))
            if row[1] == "Yuk":
                chiqim += total
            elif row[1] == "To'lov":
                kirim += total
        
        wb.close()
        balance = chiqim - kirim
        return kirim, chiqim, balance
    except:
        return 0, 0, 0


def get_overdue_companies(user_id, days=10):
    """
    Oxirgi yukdan 10+ kun o'tgan va qarzi bor firmalarni qaytaradi.
    Returns: [(company, balance, last_date, telegram_id, days_overdue), ...]
    """
    user_path = os.path.join(DATA_DIR, str(user_id))
    if not os.path.exists(user_path):
        return []
    
    overdue = []
    now = datetime.now()
    
    companies = [d for d in os.listdir(user_path) 
                 if os.path.isdir(os.path.join(user_path, d)) and not d.startswith('.')]
    
    for company in companies:
        # Balans tekshirish
        _, _, balance = _get_balance(user_id, company)
        if balance <= 0:
            continue  # Qarz yo'q
        
        # Oxirgi yuk sanasi
        last_date = _get_last_shipment_date(user_id, company)
        if not last_date:
            continue
        
        days_passed = (now - last_date).days
        if days_passed < days:
            continue  # Hali 10 kun bo'lmagan
        
        # Telegram ID bor-yo'qligini tekshirish
        config = _get_company_config(user_id, company)
        if not config:
            continue
        
        tg_id = config.get('telegram_id')
        if not tg_id:
            continue
        
        overdue.append({
            'company': company,
            'balance': balance,
            'last_date': last_date.strftime('%d.%m.%Y'),
            'telegram_id': int(tg_id),
            'days_overdue': days_passed
        })
    
    return overdue


async def send_debt_reminders(bot, owner_id):
    """Barcha qarzdorlarga eslatma yuborish"""
    overdue = get_overdue_companies(owner_id, days=10)
    
    if not overdue:
        return 0
    
    reminder_log = _load_reminder_log()
    today_key = datetime.now().strftime('%Y-%m-%d')
    sent_count = 0
    
    for item in overdue:
        company = item['company']
        tg_id = item['telegram_id']
        balance = item['balance']
        days_overdue = item['days_overdue']
        last_date = item['last_date']
        
        # Bugun allaqachon yuborilganmi?
        log_key = f"{owner_id}_{company}_{today_key}"
        if log_key in reminder_log:
            continue
        
        # Eslatma matni
        msg = (
            f"📋 <b>Qarz eslatmasi</b>\n\n"
            f"🏢 Hurmatli <b>{company}</b>,\n\n"
            f"Sizda <b>{balance:,.0f} so'm</b> miqdorida to'lanmagan qarz mavjud.\n\n"
            f"📅 Oxirgi yuk sanasi: {last_date}\n"
            f"⏰ O'tgan kunlar: <b>{days_overdue} kun</b>\n\n"
            f"Iltimos, to'lovni amalga oshiring.\n"
            f"Hurmat bilan! 🙏"
        )
        
        try:
            await bot.send_message(tg_id, msg, parse_mode="HTML")
            reminder_log[log_key] = {
                'sent_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'balance': balance,
                'telegram_id': tg_id
            }
            sent_count += 1
            logger.info(f"Eslatma yuborildi: {company} -> {tg_id}")
        except Exception as e:
            logger.error(f"Eslatma xatosi: {company} -> {tg_id}: {e}")
    
    _save_reminder_log(reminder_log)
    return sent_count


async def reminder_scheduler(bot, owner_id, check_interval_hours=12):
    """
    Background task — har 12 soatda tekshirish.
    Bot ishga tushganda boshlanadi.
    """
    while True:
        try:
            logger.info("Qarz eslatmasi tekshiruvi boshlandi...")
            sent = await send_debt_reminders(bot, owner_id)
            if sent > 0:
                # Bosh omborchiga xabar
                try:
                    await bot.send_message(
                        owner_id,
                        f"📨 <b>Qarz eslatmasi</b>\n\n"
                        f"✅ {sent} ta firmaga avtomatik eslatma yuborildi.",
                        parse_mode="HTML"
                    )
                except:
                    pass
            logger.info(f"Qarz eslatmasi: {sent} ta yuborildi.")
        except Exception as e:
            logger.error(f"Scheduler xatosi: {e}")
        
        # Keyingi tekshiruv
        await asyncio.sleep(check_interval_hours * 3600)
