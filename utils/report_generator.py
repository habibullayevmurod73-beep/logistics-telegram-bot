import io
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import os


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


def generate_report_image(title, stats_data, report_type="monthly"):
    """
    Hisobot rasmini yaratish — premium dizayn.
    """
    
    # === SHRIFTLAR ===
    font_title = _get_font(28, bold=True)
    font_subtitle = _get_font(20, bold=True)
    font_header = _get_font(16, bold=True)
    font_normal = _get_font(15)
    font_small = _get_font(13)
    font_big = _get_font(26, bold=True)
    font_tiny = _get_font(11)
    
    # === RANGLAR (premium palette) ===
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
    
    RED_DARK = (185, 28, 28)
    RED_LIGHT = (254, 226, 226)
    RED_TEXT = (220, 38, 38)
    
    GRAY = (148, 163, 184)
    GRAY_LIGHT = (241, 245, 249)
    GRAY_LINE = (226, 232, 240)
    GOLD = (217, 160, 32)
    
    # === O'LCHAMLAR ===
    WIDTH = 900
    PADDING = 30
    ROW_H = 44
    
    companies = stats_data.get('companies', [])
    top_products = stats_data.get('top_products', [])
    
    # Balandlik hisoblash
    HEIGHT = (90 +           # header
              130 +          # summary cards
              50 +           # bo'shliq + sarlavha
              38 +           # jadval sarlavha
              len(companies[:15]) * ROW_H +
              30 +           # bo'shliq
              (45 + len(top_products[:8]) * 36 + 20 if top_products else 0) +
              80 +           # footer
              30)
    HEIGHT = max(HEIGHT, 500)
    
    img = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # ===== SARLAVHA =====
    draw.rectangle([0, 0, WIDTH, 85], fill=DARK_HEADER)
    
    # Chap vertikal aksent
    draw.rectangle([0, 0, 5, 85], fill=GREEN_TEXT)
    
    icon = "📊" if report_type == "monthly" else "📈"
    draw.text((PADDING, 12), f"{icon} {title}", font=font_title, fill=WHITE)
    
    date_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    if report_type == "monthly":
        month_name = stats_data.get('month', '')
        draw.text((PADDING, 52), f"📅 {month_name}  •  {date_str}", font=font_small, fill=(160, 180, 200))
    else:
        draw.text((PADDING, 52), f"📅 Chop etilgan: {date_str}", font=font_small, fill=(160, 180, 200))
    
    # Firmalar soni
    count_text = f"{len(companies)} firma"
    bbox = draw.textbbox((0, 0), count_text, font=font_header)
    draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), 20), count_text, font=font_header, fill=(160, 180, 200))
    
    y = 95
    
    # ===== UMUMIY KO'RSATKICHLAR =====
    total_sales = stats_data.get('total_sales', 0)
    total_payments = stats_data.get('total_payments', 0)
    total_balance = total_sales - total_payments
    
    # 3 ta karta
    card_w = (WIDTH - PADDING * 4) // 3
    cards = [
        ("📦 Jami Savdo", f"{total_sales:,.0f}", GREEN_LIGHT, GREEN_TEXT, GREEN_DARK),
        ("💰 Jami Tushum", f"{total_payments:,.0f}", BLUE_LIGHT, BLUE_TEXT, BLUE_DARK),
        ("🏦 Qarz", f"{total_balance:,.0f}", RED_LIGHT if total_balance > 0 else GREEN_LIGHT, RED_TEXT if total_balance > 0 else GREEN_TEXT, RED_DARK if total_balance > 0 else GREEN_DARK),
    ]
    
    for i, (label, value, bg, text_color, border_color) in enumerate(cards):
        cx = PADDING + i * (card_w + PADDING)
        draw.rounded_rectangle([cx, y, cx + card_w, y + 110], radius=12, fill=bg)
        # Chap aksent chiziq
        draw.rounded_rectangle([cx, y, cx + 5, y + 110], radius=3, fill=border_color)
        
        draw.text((cx + 15, y + 10), label, font=font_header, fill=border_color)
        
        val_text = f"{value}"
        bbox = draw.textbbox((0, 0), val_text, font=font_big)
        vw = bbox[2] - bbox[0]
        use_font = font_big if vw < card_w - 30 else font_subtitle
        draw.text((cx + 15, y + 42), val_text, font=use_font, fill=text_color)
        draw.text((cx + 15, y + 82), "UZS", font=font_tiny, fill=border_color)
    
    y += 130
    
    # ===== FIRMALAR JADVALI =====
    y += 10
    draw.text((PADDING, y), "🏢 Firmalar bo'yicha:", font=font_subtitle, fill=DARK)
    y += 35
    
    table_x = PADDING
    table_w = WIDTH - PADDING * 2
    col_widths = [40, 230, 180, 180, 180]
    col_headers = ["#", "Firma", "Savdo", "Tushum", "Qarz"]
    
    # Header
    draw.rounded_rectangle([table_x, y, table_x + table_w, y + 38], radius=8, fill=DARK)
    cx = table_x + 10
    for header, w in zip(col_headers, col_widths):
        draw.text((cx, y + 10), header, font=font_header, fill=WHITE)
        cx += w
    y += 38
    
    # Rows
    for idx, comp in enumerate(companies[:15]):
        is_even = idx % 2 == 0
        row_bg = WHITE if is_even else GRAY_LIGHT
        
        if idx == len(companies[:15]) - 1:
            draw.rounded_rectangle([table_x, y, table_x + table_w, y + ROW_H], radius=8, fill=row_bg)
        else:
            draw.rectangle([table_x, y, table_x + table_w, y + ROW_H], fill=row_bg)
        
        # Chap rang chizig'i
        balance = comp['balance']
        if balance > 0:
            draw.rectangle([table_x, y, table_x + 4, y + ROW_H], fill=RED_TEXT)
        elif balance < 0:
            draw.rectangle([table_x, y, table_x + 4, y + ROW_H], fill=GREEN_TEXT)
        
        cx = table_x + 10
        
        draw.text((cx, y + 12), str(idx + 1), font=font_normal, fill=GRAY)
        cx += col_widths[0]
        
        company_name = comp['name']
        if len(company_name) > 22:
            company_name = company_name[:20] + "..."
        draw.text((cx, y + 12), company_name, font=font_normal, fill=DARK)
        cx += col_widths[1]
        
        draw.text((cx, y + 12), f"{comp['sales']:,.0f}", font=font_normal, fill=DARK)
        cx += col_widths[2]
        
        draw.text((cx, y + 12), f"{comp['payments']:,.0f}", font=font_normal, fill=GREEN_TEXT)
        cx += col_widths[3]
        
        balance_color = RED_TEXT if balance > 0 else (GREEN_TEXT if balance < 0 else GRAY)
        draw.text((cx, y + 12), f"{balance:,.0f}", font=font_normal, fill=balance_color)
        
        y += ROW_H
    
    y += 20
    
    # ===== TOP MAHSULOTLAR =====
    if top_products:
        draw.text((PADDING, y), "🏆 Top Mahsulotlar:", font=font_subtitle, fill=DARK)
        y += 35
        
        max_count = max(c for _, c in top_products) if top_products else 1
        bar_area_w = WIDTH - PADDING * 2 - 280
        
        for idx, (name, count) in enumerate(top_products[:8]):
            medals = ["🥇", "🥈", "🥉"]
            prefix = medals[idx] if idx < 3 else f" {idx+1}."
            
            label = f"{prefix} {name}"
            draw.text((PADDING + 10, y + 5), label, font=font_normal, fill=DARK)
            
            bar_x = PADDING + 280
            bar_full_w = bar_area_w
            bar_fill_w = max(int((count / max_count) * bar_full_w), 8)
            
            # Progress bar foni
            draw.rounded_rectangle([bar_x, y + 6, bar_x + bar_full_w, y + 24], radius=6, fill=GRAY_LIGHT)
            
            # Fill
            bar_color = GREEN_TEXT if idx < 3 else BLUE_TEXT
            draw.rounded_rectangle([bar_x, y + 6, bar_x + bar_fill_w, y + 24], radius=6, fill=bar_color)
            
            # Raqam
            count_text = f"{count:g}"
            draw.text((bar_x + bar_fill_w + 8, y + 5), count_text, font=font_small, fill=DARK)
            
            y += 32
        y += 10
    
    y += 10
    
    # ===== PASTKI FOOTER =====
    draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + 60], radius=12, fill=DARK)
    
    draw.text((PADDING + 20, y + 8), "JAMI QARZ:", font=font_header, fill=GRAY)
    
    total_text = f"{total_balance:,.0f} UZS"
    bbox = draw.textbbox((0, 0), total_text, font=font_big)
    draw.text((WIDTH - PADDING - 20 - (bbox[2] - bbox[0]), y + 14), total_text, font=font_big, fill=GOLD)
    
    draw.text((PADDING + 20, y + 38), f"Hisobot: {date_str}", font=font_tiny, fill=GRAY)
    
    y += 80
    
    # Crop
    img = img.crop((0, 0, WIDTH, y))
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', quality=95)
    buffer.seek(0)
    return buffer
