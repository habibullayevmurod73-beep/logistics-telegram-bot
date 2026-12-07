"""
Firmalar reytingi — premium rasm ko'rinishida
TOP-5: sotib oluvchilar, qarzdorlar, to'lovchilar
"""
import os
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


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


def generate_ranking_image(top_buyers, top_debtors, top_payers):
    """Firmalar reytingi rasmi"""
    
    # Shriftlar
    font_title = _get_font(28, bold=True)
    font_section = _get_font(18, bold=True)
    font_rank = _get_font(22, bold=True)
    font_name = _get_font(15, bold=True)
    font_value = _get_font(14)
    font_small = _get_font(12)
    font_tiny = _get_font(11)
    font_medal = _get_font(20, bold=True)
    
    # Ranglar
    BG = (245, 247, 250)
    WHITE = (255, 255, 255)
    DARK = (30, 40, 55)
    DARK_HEADER = (16, 42, 67)
    
    GOLD = (217, 160, 32)
    GOLD_BG = (255, 248, 220)
    GOLD_ACCENT = (180, 130, 20)
    
    GREEN_DARK = (16, 124, 65)
    GREEN_BG = (220, 252, 231)
    GREEN_TEXT = (22, 163, 74)
    
    RED = (220, 38, 38)
    RED_BG = (254, 226, 226)
    RED_TEXT = (185, 28, 28)
    
    BLUE_DARK = (30, 64, 175)
    BLUE_BG = (219, 234, 254)
    BLUE_TEXT = (37, 99, 235)
    
    GRAY = (148, 163, 184)
    GRAY_LIGHT = (241, 245, 249)
    
    MEDAL_COLORS = [
        (255, 215, 0),    # Gold
        (192, 192, 192),  # Silver
        (205, 127, 50),   # Bronze
        (100, 116, 139),  # 4th
        (100, 116, 139),  # 5th
    ]
    MEDAL_TEXTS = ["🥇", "🥈", "🥉", "4", "5"]
    
    WIDTH = 900
    PADDING = 30
    CARD_H = 58
    SECTION_GAP = 15
    
    # Balandlikni hisoblash
    n_buyers = min(len(top_buyers), 5)
    n_debtors = min(len(top_debtors), 5)
    n_payers = min(len(top_payers), 5)
    
    HEIGHT = (90 +                                        # Header
              40 + n_buyers * (CARD_H + 6) + SECTION_GAP + # Sotib oluvchilar
              40 + max(n_debtors, 1) * (CARD_H + 6) + SECTION_GAP + # Qarzdorlar
              40 + n_payers * (CARD_H + 6) + SECTION_GAP + # To'lovchilar
              70 + 20)                                     # Footer
    
    img = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # ===== HEADER =====
    draw.rectangle([0, 0, WIDTH, 85], fill=DARK_HEADER)
    draw.rectangle([0, 0, 5, 85], fill=GOLD)
    draw.text((PADDING, 15), "🏆 FIRMALAR REYTINGI", font=font_title, fill=WHITE)
    date_str = datetime.now().strftime("%d.%m.%Y")
    draw.text((PADDING, 55), f"📅 {date_str}", font=font_small, fill=(160, 180, 200))
    
    total = len(set(
        [c['name'] for c in top_buyers] + 
        [c['name'] for c in top_debtors] + 
        [c['name'] for c in top_payers]
    ))
    bbox = draw.textbbox((0, 0), f"{total} firma", font=font_section)
    draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), 30), f"{total} firma", font=font_section, fill=(160, 180, 200))
    y = 95
    
    def draw_ranking_section(y, title, emoji, items, bg_color, accent_color, text_color, value_label="so'm"):
        """Bitta reyting bo'limini chizish"""
        # Section sarlavha
        draw.text((PADDING, y), f"{emoji} {title}", font=font_section, fill=DARK)
        y += 35
        
        if not items:
            draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + CARD_H], 
                                 radius=10, fill=WHITE, outline=GRAY_LIGHT)
            draw.text((PADDING + 20, y + 18), "Ma'lumot yo'q", font=font_name, fill=GRAY)
            y += CARD_H + 6
            return y
        
        max_val = max(item['value'] for item in items) if items else 1
        
        for i, item in enumerate(items[:5]):
            cx = PADDING
            cw = WIDTH - PADDING * 2
            
            # Karta fon
            card_bg = bg_color if i == 0 else WHITE
            draw.rounded_rectangle([cx, y, cx + cw, y + CARD_H], 
                                 radius=10, fill=card_bg)
            
            # Chap accent
            draw.rounded_rectangle([cx, y, cx + 5, y + CARD_H], radius=3, fill=accent_color)
            
            # Medal / Raqam
            medal_x = cx + 18
            if i < 3:
                medal_circle_color = MEDAL_COLORS[i]
                draw.ellipse([medal_x, y + 12, medal_x + 34, y + 46], fill=medal_circle_color)
                draw.text((medal_x + 10, y + 13), str(i + 1), font=font_rank, fill=WHITE)
            else:
                draw.ellipse([medal_x, y + 12, medal_x + 34, y + 46], fill=GRAY_LIGHT)
                draw.text((medal_x + 10, y + 15), str(i + 1), font=font_rank, fill=GRAY)
            
            # Firma nomi
            name = item['name']
            if len(name) > 25:
                name = name[:23] + ".."
            draw.text((medal_x + 45, y + 8), name, font=font_name, fill=DARK)
            
            # Qiymat
            val_text = f"{item['value']:,.0f} {value_label}"
            bbox_v = draw.textbbox((0, 0), val_text, font=font_value)
            val_w = bbox_v[2] - bbox_v[0]
            draw.text((WIDTH - PADDING - val_w - 15, y + 10), val_text, font=font_value, fill=text_color)
            
            # Progress bar
            bar_x = medal_x + 45
            bar_y = y + 34
            bar_w = WIDTH - PADDING * 2 - 120 - 80
            bar_h = 12
            
            draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], 
                                 radius=6, fill=GRAY_LIGHT)
            
            if max_val > 0:
                fill_w = max(5, int(bar_w * (item['value'] / max_val)))
                draw.rounded_rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + bar_h], 
                                     radius=6, fill=accent_color)
            
            # Foiz
            if max_val > 0:
                pct = int(100 * item['value'] / max_val)
                draw.text((bar_x + bar_w + 5, bar_y - 2), f"{pct}%", font=font_tiny, fill=GRAY)
            
            y += CARD_H + 6
        
        return y
    
    # ===== SOTIB OLUVCHILAR =====
    buyers_items = [{'name': c['name'], 'value': c['sales']} for c in top_buyers]
    y = draw_ranking_section(y, "Eng ko'p sotib olganlar", "📦", buyers_items, 
                            GOLD_BG, GOLD_ACCENT, GOLD_ACCENT)
    y += SECTION_GAP
    
    # ===== QARZDORLAR =====
    debtor_items = [{'name': c['name'], 'value': c['balance']} for c in top_debtors]
    y = draw_ranking_section(y, "Eng katta qarzdorlar", "📉", debtor_items,
                            RED_BG, RED, RED_TEXT)
    y += SECTION_GAP
    
    # ===== TO'LOVCHILAR =====
    payer_items = [{'name': c['name'], 'value': c['payments']} for c in top_payers]
    y = draw_ranking_section(y, "Eng ko'p to'lovchilar", "💰", payer_items,
                            BLUE_BG, BLUE_DARK, BLUE_TEXT)
    y += SECTION_GAP
    
    # ===== FOOTER =====
    draw.rounded_rectangle([PADDING, y, WIDTH - PADDING, y + 55], radius=12, fill=DARK)
    draw.text((PADDING + 20, y + 8), "FIRMALAR REYTINGI", font=font_section, fill=GRAY)
    ts = datetime.now().strftime('%d.%m.%Y %H:%M')
    bbox = draw.textbbox((0, 0), ts, font=font_small)
    draw.text((WIDTH - PADDING - 20 - (bbox[2] - bbox[0]), y + 18), ts, font=font_small, fill=GOLD)
    draw.text((PADDING + 20, y + 35), "Avtomatik tayyorlangan", font=font_tiny, fill=GRAY)
    y += 65
    
    img = img.crop((0, 0, WIDTH, y))
    buf = BytesIO()
    img.save(buf, format='PNG', quality=95)
    buf.seek(0)
    return buf
