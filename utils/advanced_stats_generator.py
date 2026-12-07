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


def _format_sum(value):
    """Katta sonlarni qisqartirish: 12,500,000 → 12.5M"""
    if abs(value) >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f}B"
    elif abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    elif abs(value) >= 1_000:
        return f"{value / 1_000:.0f}K"
    return f"{value:,.0f}"


def generate_advanced_stats_image(trends, daily_stats, top_products, debtors):
    """
    Kengaytirilgan statistika rasmi — premium dizayn.
    """
    
    font_title = _get_font(28, bold=True)
    font_subtitle = _get_font(20, bold=True)
    font_header = _get_font(16, bold=True)
    font_normal = _get_font(15)
    font_small = _get_font(13)
    font_tiny = _get_font(11)
    font_big = _get_font(26, bold=True)
    
    # === RANGLAR (premium palette) ===
    BG = (245, 247, 250)
    WHITE = (255, 255, 255)
    DARK = (30, 40, 55)
    DARK_HEADER = (16, 42, 67)
    
    GREEN_DARK = (16, 124, 65)
    GREEN_LIGHT = (220, 252, 231)
    GREEN_TEXT = (22, 163, 74)
    GREEN_BAR = (34, 197, 94)
    
    BLUE_DARK = (30, 64, 175)
    BLUE_LIGHT = (219, 234, 254)
    BLUE_TEXT = (37, 99, 235)
    BLUE_BAR = (96, 165, 250)
    
    RED_DARK = (185, 28, 28)
    RED_LIGHT = (254, 226, 226)
    RED_TEXT = (220, 38, 38)
    
    GRAY = (148, 163, 184)
    GRAY_LIGHT = (241, 245, 249)
    GRAY_LINE = (226, 232, 240)
    GRAY_TEXT = (100, 116, 139)
    GOLD = (217, 160, 32)
    PURPLE = (124, 58, 237)
    PURPLE_LIGHT = (237, 233, 254)
    
    WIDTH = 900
    PADDING = 30
    chart_height = 250
    
    HEIGHT = (90 +
              130 +
              20 +
              (35 + chart_height + 60 if trends else 0) +
              (40 + (len(trends) + 1) * 38 + 20 if trends and len(trends) > 1 else 0) +
              (40 + max(len(top_products), 1) * 36 + 20 if top_products else 0) +
              (40 + (len(debtors[:5]) + 1) * 44 + 20 if debtors else 0) +
              80 + 30)
    
    img = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # ===== SARLAVHA =====
    draw.rectangle([0, 0, WIDTH, 85], fill=DARK_HEADER)
    draw.rectangle([0, 0, 5, 85], fill=PURPLE)
    
    draw.text((PADDING, 12), "📊 KENGAYTIRILGAN STATISTIKA", font=font_title, fill=WHITE)
    draw.text((PADDING, 52), f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}", font=font_small, fill=(160, 180, 200))
    y = 95
    
    # ===== BUGUNGI KO'RSATKICHLAR =====
    card_w = (WIDTH - PADDING * 3) // 2
    
    # Savdo karta
    draw.rounded_rectangle([PADDING, y, PADDING + card_w, y + 110], radius=12, fill=GREEN_LIGHT)
    draw.rounded_rectangle([PADDING, y, PADDING + 5, y + 110], radius=3, fill=GREEN_DARK)
    draw.text((PADDING + 15, y + 10), "📦 Bugungi Savdo", font=font_header, fill=GREEN_DARK)
    sales_val = daily_stats.get('sales', 0)
    draw.text((PADDING + 15, y + 42), f"{sales_val:,.0f}", font=font_big, fill=GREEN_TEXT)
    draw.text((PADDING + 15, y + 82), "UZS", font=font_tiny, fill=GREEN_DARK)
    
    # Tushum karta
    cx2 = PADDING * 2 + card_w
    draw.rounded_rectangle([cx2, y, cx2 + card_w, y + 110], radius=12, fill=BLUE_LIGHT)
    draw.rounded_rectangle([cx2, y, cx2 + 5, y + 110], radius=3, fill=BLUE_DARK)
    draw.text((cx2 + 15, y + 10), "💰 Bugungi Tushum", font=font_header, fill=BLUE_DARK)
    pay_val = daily_stats.get('payments', 0)
    draw.text((cx2 + 15, y + 42), f"{pay_val:,.0f}", font=font_big, fill=BLUE_TEXT)
    draw.text((cx2 + 15, y + 82), "UZS", font=font_tiny, fill=BLUE_DARK)
    
    y += 130
    
    # ===== OYMA-OY GRAFIK =====
    if trends and any(t['sales'] > 0 or t['payments'] > 0 for t in trends):
        draw.text((PADDING, y), "📈 Oyma-oy Savdo va Tushum:", font=font_subtitle, fill=DARK)
        y += 35
        
        # Grafik foni
        chart_x = PADDING + 65
        chart_w = WIDTH - chart_x - PADDING - 10
        chart_top = y + 5
        chart_bottom = y + chart_height
        
        # Grafik uchun rounded background
        draw.rounded_rectangle([PADDING, y - 5, WIDTH - PADDING, chart_bottom + 50], radius=12, fill=WHITE)
        
        max_val = max(max(t['sales'] for t in trends), max(t['payments'] for t in trends), 1)
        
        # Y o'qi grid chiziqlari
        for i in range(5):
            ly = chart_top + i * (chart_height // 4)
            val = max_val * (1 - i / 4)
            draw.line([(chart_x, ly), (chart_x + chart_w, ly)], fill=GRAY_LINE, width=1)
            draw.text((PADDING + 5, ly - 8), _format_sum(val), font=font_tiny, fill=GRAY_TEXT)
        draw.line([(chart_x, chart_bottom), (chart_x + chart_w, chart_bottom)], fill=GRAY, width=2)
        
        # Barlar
        n = len(trends)
        group_w = chart_w / n
        bar_w = max(group_w * 0.3, 18)
        
        for i, t in enumerate(trends):
            cx = chart_x + i * group_w + group_w / 2
            
            if t['sales'] > 0:
                bar_h = (t['sales'] / max_val) * (chart_height - 10)
                bx1 = cx - bar_w - 2
                bx2 = cx - 2
                by1 = chart_bottom - bar_h
                draw.rounded_rectangle([bx1, by1, bx2, chart_bottom], radius=4, fill=GREEN_BAR)
                sv = _format_sum(t['sales'])
                bbox = draw.textbbox((0, 0), sv, font=font_tiny)
                sw = bbox[2] - bbox[0]
                draw.text((bx1 + (bar_w - sw) // 2, by1 - 16), sv, font=font_tiny, fill=GREEN_DARK)
            
            if t['payments'] > 0:
                bar_h = (t['payments'] / max_val) * (chart_height - 10)
                bx1 = cx + 2
                bx2 = cx + bar_w + 2
                by1 = chart_bottom - bar_h
                draw.rounded_rectangle([bx1, by1, bx2, chart_bottom], radius=4, fill=BLUE_BAR)
                pv = _format_sum(t['payments'])
                bbox = draw.textbbox((0, 0), pv, font=font_tiny)
                pw = bbox[2] - bbox[0]
                draw.text((bx1 + (bar_w - pw) // 2, by1 - 16), pv, font=font_tiny, fill=BLUE_DARK)
            
            # Oy nomi
            bbox = draw.textbbox((0, 0), t['month'], font=font_tiny)
            mw = bbox[2] - bbox[0]
            draw.text((cx - mw // 2, chart_bottom + 6), t['month'], font=font_tiny, fill=DARK)
        
        # Legend
        ly = chart_bottom + 25
        draw.rounded_rectangle([chart_x, ly, chart_x + 16, ly + 12], radius=3, fill=GREEN_BAR)
        draw.text((chart_x + 22, ly - 2), "Savdo", font=font_small, fill=DARK)
        draw.rounded_rectangle([chart_x + 110, ly, chart_x + 126, ly + 12], radius=3, fill=BLUE_BAR)
        draw.text((chart_x + 132, ly - 2), "Tushum", font=font_small, fill=DARK)
        
        y = chart_bottom + 55
    
    # ===== O'SISH JADVALI =====
    if trends and len(trends) > 1:
        y += 10
        draw.text((PADDING, y), "📊 Oylik O'sish:", font=font_subtitle, fill=DARK)
        y += 35
        
        table_x = PADDING
        table_w = WIDTH - PADDING * 2
        g_col_widths = [200, 200, 200, table_w - 600]
        g_headers = ["Oy", "Savdo", "Tushum", "O'sish"]
        ROW_H_G = 38
        
        # Header
        draw.rounded_rectangle([table_x, y, table_x + table_w, y + 38], radius=8, fill=DARK)
        cx = table_x + 10
        for h, w in zip(g_headers, g_col_widths):
            draw.text((cx, y + 10), h, font=font_header, fill=WHITE)
            cx += w
        y += 38
        
        for idx, t in enumerate(trends):
            is_even = idx % 2 == 0
            row_bg = WHITE if is_even else GRAY_LIGHT
            
            if idx == len(trends) - 1:
                draw.rounded_rectangle([table_x, y, table_x + table_w, y + ROW_H_G], radius=8, fill=row_bg)
            else:
                draw.rectangle([table_x, y, table_x + table_w, y + ROW_H_G], fill=row_bg)
            
            growth_text = f"{t['growth']:+.1f}%" if idx > 0 else "—"
            growth_color = GREEN_TEXT if t.get('growth', 0) >= 0 else RED_TEXT
            if idx == 0:
                growth_color = GRAY_TEXT
            
            # O'sish uchun chap chiziq
            if idx > 0:
                if t.get('growth', 0) >= 0:
                    draw.rectangle([table_x, y, table_x + 4, y + ROW_H_G], fill=GREEN_TEXT)
                else:
                    draw.rectangle([table_x, y, table_x + 4, y + ROW_H_G], fill=RED_TEXT)
            
            cx = table_x + 10
            draw.text((cx, y + 10), t['month'], font=font_normal, fill=DARK)
            cx += g_col_widths[0]
            draw.text((cx, y + 10), f"{t['sales']:,.0f}", font=font_normal, fill=DARK)
            cx += g_col_widths[1]
            draw.text((cx, y + 10), f"{t['payments']:,.0f}", font=font_normal, fill=GREEN_TEXT)
            cx += g_col_widths[2]
            draw.text((cx, y + 10), growth_text, font=font_header, fill=growth_color)
            
            y += ROW_H_G
        y += 15
    
    # ===== TOP MAHSULOTLAR =====
    if top_products:
        y += 10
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
            
            draw.rounded_rectangle([bar_x, y + 6, bar_x + bar_full_w, y + 24], radius=6, fill=GRAY_LIGHT)
            
            bar_color = GREEN_BAR if idx < 3 else BLUE_BAR
            draw.rounded_rectangle([bar_x, y + 6, bar_x + bar_fill_w, y + 24], radius=6, fill=bar_color)
            
            count_text = f"{count:g}"
            draw.text((bar_x + bar_fill_w + 8, y + 5), count_text, font=font_small, fill=DARK)
            
            y += 32
        y += 10
    
    # ===== QARZDORLAR =====
    if debtors:
        y += 10
        draw.text((PADDING, y), "📉 Eng katta qarzdorlar:", font=font_subtitle, fill=DARK)
        y += 35
        
        table_x = PADDING
        table_w = WIDTH - PADDING * 2
        d_col_widths = [40, 350, table_w - 390]
        d_headers = ["#", "Firma", "Qarz summasi"]
        ROW_H_D = 44
        
        # Header
        draw.rounded_rectangle([table_x, y, table_x + table_w, y + 38], radius=8, fill=RED_DARK)
        cx = table_x + 10
        for h, w in zip(d_headers, d_col_widths):
            draw.text((cx, y + 10), h, font=font_header, fill=WHITE)
            cx += w
        y += 38
        
        for idx, (name, balance) in enumerate(debtors[:5]):
            is_even = idx % 2 == 0
            row_bg = RED_LIGHT if is_even else WHITE
            
            if idx == min(len(debtors[:5]) - 1, 4):
                draw.rounded_rectangle([table_x, y, table_x + table_w, y + ROW_H_D], radius=8, fill=row_bg)
            else:
                draw.rectangle([table_x, y, table_x + table_w, y + ROW_H_D], fill=row_bg)
            
            draw.rectangle([table_x, y, table_x + 4, y + ROW_H_D], fill=RED_TEXT)
            
            cx = table_x + 10
            draw.text((cx, y + 12), str(idx + 1), font=font_normal, fill=GRAY)
            cx += d_col_widths[0]
            
            dname = name if len(name) <= 28 else name[:26] + "..."
            draw.text((cx, y + 12), dname, font=font_normal, fill=DARK)
            cx += d_col_widths[1]
            
            draw.text((cx, y + 12), f"{balance:,.0f} UZS", font=font_header, fill=RED_TEXT)
            
            y += ROW_H_D
        y += 15
    
    # ===== PASTKI FOOTER =====
    y += 10
    draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + 60], radius=12, fill=DARK)
    
    draw.text((PADDING + 20, y + 8), "KENGAYTIRILGAN STATISTIKA", font=font_header, fill=GRAY)
    
    date_text = f"Hisobot: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    bbox = draw.textbbox((0, 0), date_text, font=font_small)
    draw.text((WIDTH - PADDING - 20 - (bbox[2] - bbox[0]), y + 22), date_text, font=font_small, fill=GOLD)
    
    draw.text((PADDING + 20, y + 38), "Avtomatik tayyorlangan hisobot", font=font_tiny, fill=GRAY)
    
    y += 80
    
    # Crop
    img = img.crop((0, 0, WIDTH, y))
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', quality=95)
    buffer.seek(0)
    return buffer
