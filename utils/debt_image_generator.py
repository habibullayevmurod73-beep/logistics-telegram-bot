from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from datetime import datetime
import os

def generate_debts_image(debts_data, total_debt, total_paid):
    """
    debts_data: [{'company': str, 'sales': float, 'payments': float, 'balance': float}, ...]
    """
    
    # --- Shriftlar ---
    try:
        font_dir = os.path.join(os.path.dirname(__file__), '..', 'fonts')
        font_title = ImageFont.truetype(os.path.join(font_dir, 'arial.ttf'), 28)
        font_header = ImageFont.truetype(os.path.join(font_dir, 'arial.ttf'), 18)
        font_body = ImageFont.truetype(os.path.join(font_dir, 'arial.ttf'), 16)
        font_small = ImageFont.truetype(os.path.join(font_dir, 'arial.ttf'), 14)
        font_total = ImageFont.truetype(os.path.join(font_dir, 'arial.ttf'), 22)
    except:
        font_title = ImageFont.load_default()
        font_header = font_body = font_small = font_total = font_title
    
    # --- Ranglar ---
    WHITE = (255, 255, 255)
    BG = (245, 247, 250)
    DARK = (30, 40, 55)
    GREEN_DARK = (16, 124, 65)
    GREEN_LIGHT = (220, 252, 231)
    GREEN_TEXT = (22, 163, 74)
    RED_LIGHT = (254, 226, 226)
    RED_TEXT = (220, 38, 38)
    RED_DARK = (185, 28, 28)
    BLUE = (37, 99, 235)
    GRAY = (148, 163, 184)
    GRAY_LIGHT = (241, 245, 249)
    GRAY_LINE = (226, 232, 240)
    GOLD = (217, 160, 32)
    
    # --- O'lchamlar ---
    WIDTH = 900
    PADDING = 30
    ROW_H = 48
    
    num_rows = len(debts_data)
    HEIGHT = (90 +           # header
              130 +          # summary cards
              20 +           # bo'shliq
              35 +           # jadval sarlavha
              num_rows * ROW_H +  # qatorlar
              20 +           # bo'shliq
              80 +           # umumiy
              40)            # pastki
    HEIGHT = max(HEIGHT, 450)
    
    img = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # ===== SARLAVHA =====
    draw.rectangle([0, 0, WIDTH, 85], fill=GREEN_DARK)
    draw.text((PADDING, 12), "📋 BARCHA QARZLAR", font=font_title, fill=WHITE)
    draw.text((PADDING, 52), f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}", font=font_small, fill=(200, 230, 200))
    
    # Firmalar soni
    count_text = f"{num_rows} ta firma"
    bbox = draw.textbbox((0, 0), count_text, font=font_header)
    draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), 18), count_text, font=font_header, fill=(200, 230, 200))
    y = 95
    
    # ===== UMUMIY KARTALAR =====
    card_w = (WIDTH - PADDING * 3) // 2
    
    # Umumiy qarz
    draw.rounded_rectangle([PADDING, y, PADDING + card_w, y + 110], radius=12, fill=RED_LIGHT)
    draw.text((PADDING + 15, y + 10), "📉 Umumiy qarz", font=font_header, fill=RED_DARK)
    draw.text((PADDING + 15, y + 42), f"{total_debt:,.0f}", font=font_title, fill=RED_TEXT)
    draw.text((PADDING + 15, y + 82), "UZS", font=font_small, fill=RED_DARK)
    
    # Umumiy to'langan
    x2 = PADDING * 2 + card_w
    draw.rounded_rectangle([x2, y, x2 + card_w, y + 110], radius=12, fill=GREEN_LIGHT)
    draw.text((x2 + 15, y + 10), "💰 Umumiy to'langan", font=font_header, fill=GREEN_DARK)
    draw.text((x2 + 15, y + 42), f"{total_paid:,.0f}", font=font_title, fill=GREEN_TEXT)
    draw.text((x2 + 15, y + 82), "UZS", font=font_small, fill=GREEN_DARK)
    
    y += 130
    
    # ===== JADVAL =====
    table_x = PADDING
    table_w = WIDTH - PADDING * 2
    
    # Jadval sarlavha
    draw.rounded_rectangle([table_x, y, table_x + table_w, y + 35], radius=8, fill=DARK)
    
    col_widths = [40, 230, 180, 180, 180]  # #, Firma, Yuk, To'lov, Qarz
    headers = ["#", "Firma", "Yuk", "To'lov", "Qarz"]
    cx = table_x + 10
    for i, (header, w) in enumerate(zip(headers, col_widths)):
        draw.text((cx, y + 8), header, font=font_body, fill=WHITE)
        cx += w
    y += 35
    
    # Qatorlar
    for idx, d in enumerate(debts_data):
        is_even = idx % 2 == 0
        row_bg = WHITE if is_even else GRAY_LIGHT
        
        # Qator foni
        if idx == len(debts_data) - 1:
            draw.rounded_rectangle([table_x, y, table_x + table_w, y + ROW_H], radius=8, fill=row_bg)
        else:
            draw.rectangle([table_x, y, table_x + table_w, y + ROW_H], fill=row_bg)
        
        # Qarz statusiga qarab chiziq
        balance = d['balance']
        if balance > 0:
            draw.rectangle([table_x, y, table_x + 4, y + ROW_H], fill=RED_TEXT)
        elif balance < 0:
            draw.rectangle([table_x, y, table_x + 4, y + ROW_H], fill=GREEN_TEXT)
        
        cx = table_x + 10
        
        # Raqam
        draw.text((cx, y + 14), str(idx + 1), font=font_body, fill=GRAY)
        cx += col_widths[0]
        
        # Firma nomi
        company_name = d['company']
        if len(company_name) > 22:
            company_name = company_name[:20] + "..."
        draw.text((cx, y + 14), company_name, font=font_body, fill=DARK)
        cx += col_widths[1]
        
        # Yuk
        draw.text((cx, y + 14), f"{d['sales']:,.0f}", font=font_body, fill=DARK)
        cx += col_widths[2]
        
        # To'lov
        draw.text((cx, y + 14), f"{d['payments']:,.0f}", font=font_body, fill=GREEN_TEXT)
        cx += col_widths[3]
        
        # Qarz
        if balance > 0:
            balance_color = RED_TEXT
        elif balance < 0:
            balance_color = GREEN_TEXT
        else:
            balance_color = GRAY
        draw.text((cx, y + 14), f"{balance:,.0f}", font=font_body, fill=balance_color)
        
        y += ROW_H
    
    y += 20
    
    # ===== PASTKI UMUMIY =====
    draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + 60], radius=12, fill=DARK)
    
    total_all = total_debt
    draw.text((PADDING + 20, y + 8), "JAMI QARZ:", font=font_header, fill=GRAY)
    
    total_text = f"{total_all:,.0f} UZS"
    bbox = draw.textbbox((0, 0), total_text, font=font_total)
    draw.text((WIDTH - PADDING - 20 - (bbox[2] - bbox[0]), y + 18), total_text, font=font_total, fill=GOLD)
    
    date_text = f"Hisobot: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    draw.text((PADDING + 20, y + 38), date_text, font=font_small, fill=GRAY)
    
    # Save
    buffer = BytesIO()
    img.save(buffer, format='PNG', quality=95)
    buffer.seek(0)
    return buffer
