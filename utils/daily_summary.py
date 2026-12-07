"""
Kunlik xulosa — har kuni kechqurun bosh omborchiga
kunlik savdo, to'lov, yangi qarzlar haqida hisobot.
"""
import os
import json
import asyncio
import logging
from datetime import datetime
from openpyxl import load_workbook
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')


def _get_font(size, bold=False):
    try:
        font_dir = os.path.join(os.path.dirname(__file__), '..', 'fonts')
        name = 'arialbd.ttf' if bold else 'arial.ttf'
        return ImageFont.truetype(os.path.join(font_dir, name), size)
    except:
        try:
            name = 'arialbd.ttf' if bold else 'arial.ttf'
            return ImageFont.truetype(name, size)
        except:
            return ImageFont.load_default()


def get_daily_summary(user_id):
    """Bugungi kunlik ma'lumotlarni yig'ish"""
    user_path = os.path.join(DATA_DIR, str(user_id))
    if not os.path.exists(user_path):
        return None
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    total_sales = 0
    total_payments = 0
    transactions_count = 0
    companies_active = []
    products_sold = {}
    
    companies = [d for d in os.listdir(user_path) 
                 if os.path.isdir(os.path.join(user_path, d)) and not d.startswith('.')]
    
    for company in companies:
        file_path = os.path.join(user_path, company, 'transactions.xlsx')
        if not os.path.exists(file_path):
            continue
        
        try:
            wb = load_workbook(file_path, data_only=True)
            ws = wb.active
            
            company_active = False
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]:
                    continue
                
                date_val = row[0]
                try:
                    if isinstance(date_val, datetime):
                        row_date = date_val.strftime('%Y-%m-%d')
                    elif isinstance(date_val, str):
                        row_date = date_val.strip()[:10]
                    else:
                        # int, float yoki boshqa tur — o'tkazib yuborish
                        continue
                except Exception:
                    continue
                
                if row_date != today:
                    continue
                
                company_active = True
                transactions_count += 1
                try:
                    total = float(str(row[5] or 0).replace(',', '').replace(' ', ''))
                except (ValueError, TypeError):
                    total = 0
                
                tur = str(row[1] or '')
                if tur == "Yuk":
                    total_sales += total
                    prod = str(row[2] or "Noma'lum")
                    try:
                        count_val = float(str(row[3] or 0).replace(',', '').replace(' ', ''))
                    except (ValueError, TypeError):
                        count_val = 0
                    products_sold[prod] = products_sold.get(prod, 0) + count_val
                elif tur == "To'lov":
                    total_payments += total
            
            if company_active:
                companies_active.append(company)
            wb.close()
        except Exception as e:
            logger.warning(f"daily_summary: {company} o'qishda xatolik: {e}")
            continue
    
    # Top 5 mahsulot
    top_products = sorted(products_sold.items(), key=lambda x: x[1], reverse=True)[:5]
    
    return {
        'date': today,
        'total_sales': total_sales,
        'total_payments': total_payments,
        'transactions_count': transactions_count,
        'companies_count': len(companies_active),
        'companies': companies_active,
        'top_products': top_products,
        'total_companies': len(companies)
    }


def generate_daily_summary_image(summary):
    """Kunlik xulosa rasmi"""
    
    font_title = _get_font(28, bold=True)
    font_header = _get_font(17, bold=True)
    font_normal = _get_font(15)
    font_small = _get_font(13)
    font_tiny = _get_font(11)
    font_big = _get_font(26, bold=True)
    
    BG = (245, 247, 250)
    WHITE = (255, 255, 255)
    DARK = (30, 40, 55)
    DARK_HEADER = (16, 42, 67)
    GREEN_DARK = (16, 124, 65)
    GREEN_LIGHT = (220, 252, 231)
    GREEN_TEXT = (22, 163, 74)
    BLUE_DARK = (30, 64, 175)
    BLUE_LIGHT = (219, 234, 254)
    BLUE_TEXT = (37, 99, 235)
    ORANGE = (234, 88, 12)
    ORANGE_LIGHT = (255, 237, 213)
    GRAY = (148, 163, 184)
    GRAY_LIGHT = (241, 245, 249)
    GOLD = (217, 160, 32)
    
    WIDTH = 900
    PADDING = 30
    
    num_products = len(summary['top_products'])
    num_companies = len(summary['companies'])
    
    HEIGHT = (90 + 130 + 20 +
              (40 + num_companies * 28 + 15 if num_companies else 0) +
              (40 + num_products * 30 + 15 if num_products else 0) +
              80 + 30)
    HEIGHT = max(HEIGHT, 400)
    
    img = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # Header
    draw.rectangle([0, 0, WIDTH, 85], fill=DARK_HEADER)
    draw.rectangle([0, 0, 5, 85], fill=ORANGE)
    
    date_str = datetime.now().strftime("%d.%m.%Y")
    draw.text((PADDING, 12), f"📋 KUNLIK XULOSA", font=font_title, fill=WHITE)
    draw.text((PADDING, 52), f"📅 {date_str}", font=font_small, fill=(160, 180, 200))
    
    trx_text = f"{summary['transactions_count']} ta operatsiya"
    bbox = draw.textbbox((0, 0), trx_text, font=font_header)
    draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), 20), trx_text, font=font_header, fill=(160, 180, 200))
    y = 95
    
    # 3 karta
    card_w = (WIDTH - PADDING * 4) // 3
    cards = [
        ("📦 Savdo", f"{summary['total_sales']:,.0f}", GREEN_LIGHT, GREEN_TEXT, GREEN_DARK),
        ("💰 Tushum", f"{summary['total_payments']:,.0f}", BLUE_LIGHT, BLUE_TEXT, BLUE_DARK),
        ("🏢 Firmalar", f"{summary['companies_count']}", ORANGE_LIGHT, ORANGE, ORANGE),
    ]
    
    for i, (label, value, bg, text_color, accent) in enumerate(cards):
        cx = PADDING + i * (card_w + PADDING)
        draw.rounded_rectangle([cx, y, cx + card_w, y + 110], radius=12, fill=bg)
        draw.rounded_rectangle([cx, y, cx + 5, y + 110], radius=3, fill=accent)
        draw.text((cx + 15, y + 10), label, font=font_header, fill=accent)
        draw.text((cx + 15, y + 42), value, font=font_big, fill=text_color)
        if i < 2:
            draw.text((cx + 15, y + 82), "UZS", font=font_tiny, fill=accent)
        else:
            draw.text((cx + 15, y + 82), f"/ {summary['total_companies']}", font=font_tiny, fill=accent)
    
    y += 130
    
    # Faol firmalar
    if summary['companies']:
        draw.text((PADDING, y), "🏢 Bugun faol firmalar:", font=font_header, fill=DARK)
        y += 30
        for i, comp in enumerate(summary['companies'][:10]):
            draw.text((PADDING + 15, y), f"• {comp}", font=font_normal, fill=DARK)
            y += 26
        y += 10
    
    # Top mahsulotlar
    if summary['top_products']:
        draw.text((PADDING, y), "🏆 Bugun eng ko'p sotilgan:", font=font_header, fill=DARK)
        y += 30
        medals = ["🥇", "🥈", "🥉", "4.", "5."]
        for i, (name, count) in enumerate(summary['top_products']):
            prefix = medals[i] if i < len(medals) else f"{i+1}."
            draw.text((PADDING + 15, y), f"{prefix} {name} — {count:g} ta", font=font_normal, fill=DARK)
            y += 28
        y += 10
    
    y += 10
    # Footer
    draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + 55], radius=12, fill=DARK)
    draw.text((PADDING + 20, y + 8), "KUNLIK XULOSA", font=font_header, fill=GRAY)
    ts = datetime.now().strftime('%d.%m.%Y %H:%M')
    bbox = draw.textbbox((0, 0), ts, font=font_small)
    draw.text((WIDTH - PADDING - 20 - (bbox[2] - bbox[0]), y + 18), ts, font=font_small, fill=GOLD)
    draw.text((PADDING + 20, y + 33), "Avtomatik tayyorlangan", font=font_tiny, fill=GRAY)
    y += 70
    
    img = img.crop((0, 0, WIDTH, y))
    buf = BytesIO()
    img.save(buf, format='PNG', quality=95)
    buf.seek(0)
    return buf


async def daily_summary_scheduler(bot, owner_id, hour=21):
    """Har kuni kechqurun xulosa yuborish"""
    from datetime import timedelta
    while True:
        now = datetime.now()
        target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
        if now >= target:
            target = target + timedelta(days=1)  # FIX: day+1 oy oxirida xato beradi
        
        wait_seconds = (target - now).total_seconds()
        await asyncio.sleep(wait_seconds)
        
        try:
            summary = get_daily_summary(owner_id)
            if summary and summary['transactions_count'] > 0:
                from aiogram.types import InputFile
                img_buf = generate_daily_summary_image(summary)
                photo = InputFile(img_buf, filename=f"xulosa_{summary['date']}.png")
                
                caption = (
                    f"📋 <b>Kunlik xulosa — {datetime.now().strftime('%d.%m.%Y')}</b>\n\n"
                    f"📦 Savdo: {summary['total_sales']:,.0f} so'm\n"
                    f"💰 Tushum: {summary['total_payments']:,.0f} so'm\n"
                    f"🏢 Faol firmalar: {summary['companies_count']} ta\n"
                    f"📝 Operatsiyalar: {summary['transactions_count']} ta"
                )
                
                await bot.send_photo(owner_id, photo, caption=caption, parse_mode="HTML")
            else:
                await bot.send_message(
                    owner_id,
                    f"📋 <b>Kunlik xulosa — {datetime.now().strftime('%d.%m.%Y')}</b>\n\n"
                    f"Bugun hech qanday operatsiya bo'lmadi.",
                    parse_mode="HTML"
                )
        except Exception as e:
            logger.error(f"Kunlik xulosa xatosi: {e}")
