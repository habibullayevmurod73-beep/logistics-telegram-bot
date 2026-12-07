import os
import io
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime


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


def generate_invoice_image(
    shipment_id,
    company,
    phone,
    products,
    total_sum,
    total_weight,
    balance,
    admin_name="",
    ombor_name="OMBOR-1"
):
    """
    Faktura rasmini yaratish — rasmdagi dizayn.
    """
    
    # === SHRIFTLAR ===
    font_title = _get_font(28, bold=True)
    font_header = _get_font(18, bold=True)
    font_normal = _get_font(16)
    font_small = _get_font(14)
    font_tiny = _get_font(12)
    font_total_label = _get_font(20, bold=True)
    font_total_val = _get_font(20, bold=True)
    
    # === RANGLAR ===
    GREEN_DARK = (34, 139, 34)
    GREEN_HEADER = (0, 128, 0)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY_BG = (245, 245, 245)
    GRAY_LINE = (200, 200, 200)
    GRAY_TEXT = (128, 128, 128)
    RED = (200, 0, 0)
    
    # === O'LCHAMLAR ===
    WIDTH = 900
    PADDING = 30
    ROW_HEIGHT = 40
    HEADER_ROW_H = 45
    
    col_widths = [50, 280, 100, 110, 130, 170]
    col_headers = ["№", "Mahsulot", "Soni", "Og'irlik", "Narx", "Summa"]
    TABLE_W = sum(col_widths)
    TABLE_X = (WIDTH - TABLE_W) // 2
    
    num_products = len(products)
    HEIGHT = (85 +
              75 +
              HEADER_ROW_H +
              num_products * ROW_HEIGHT +
              ROW_HEIGHT +
              25 +
              50 +   # jami to'lov
              10 +
              50 +   # joriy qarz
              30 +
              40)
    
    img = Image.new('RGB', (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(img)
    y = 0
    
    # ===== YASHIL HEADER =====
    draw.rectangle([0, 0, WIDTH, 80], fill=GREEN_DARK)
    
    date_str = datetime.now().strftime("%Y-%m-%d")
    draw.text((PADDING, 12), f"SOTUV FAKTURASI № {shipment_id}", font=font_title, fill=WHITE)
    draw.text((PADDING, 50), f"Sana: {date_str}", font=font_small, fill=WHITE)
    
    # O'ng — ombor nomi
    bbox = draw.textbbox((0, 0), ombor_name, font=font_header)
    draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), 15), ombor_name, font=font_header, fill=WHITE)
    
    y = 85
    
    # ===== MIJOZ MA'LUMOTLARI =====
    draw.text((PADDING, y), f"Mijoz: {company}", font=font_header, fill=BLACK)
    y += 28
    if phone and phone != "Mavjud emas":
        draw.text((PADDING, y), f"☎ Tel: {phone}", font=font_normal, fill=BLACK)
    if admin_name:
        admin_text = f"Mas'ul: {admin_name}"
        bbox = draw.textbbox((0, 0), admin_text, font=font_normal)
        draw.text((WIDTH - PADDING - (bbox[2] - bbox[0]), y), admin_text, font=font_normal, fill=BLACK)
    y += 30
    
    # ===== JADVAL HEADER =====
    draw.rectangle([TABLE_X, y, TABLE_X + TABLE_W, y + HEADER_ROW_H], fill=GREEN_HEADER)
    
    x = TABLE_X
    for i, (header, w) in enumerate(zip(col_headers, col_widths)):
        bbox = draw.textbbox((0, 0), header, font=font_header)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = x + (w - tw) // 2
        ty = y + (HEADER_ROW_H - th) // 2
        draw.text((tx, ty), header, font=font_header, fill=WHITE)
        if i > 0:
            draw.line([(x, y), (x, y + HEADER_ROW_H)], fill=WHITE, width=1)
        x += w
    
    draw.rectangle([TABLE_X, y, TABLE_X + TABLE_W, y + HEADER_ROW_H], outline=GREEN_HEADER, width=2)
    y += HEADER_ROW_H
    
    # ===== JADVAL QATORLARI =====
    for row_idx, p in enumerate(products):
        bg = GRAY_BG if row_idx % 2 == 0 else WHITE
        draw.rectangle([TABLE_X, y, TABLE_X + TABLE_W, y + ROW_HEIGHT], fill=bg)
        
        unit = p.get('unit', 'dona')
        if unit == 'kg':
            soni_val = "—"
            ogirlik_val = f"{p['count']:,.2f} kg"
        else:
            soni_val = f"{p['count']:g}"
            ogirlik_val = "—"
        
        row_data = [
            str(row_idx + 1),
            p['name'],
            soni_val,
            ogirlik_val,
            f"{p['price']:,.0f}",
            f"{p['total']:,.0f}",
        ]
        
        x = TABLE_X
        for i, (cell, w) in enumerate(zip(row_data, col_widths)):
            font_use = font_small if i == 1 else font_normal
            bbox = draw.textbbox((0, 0), cell, font=font_use)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            
            if i == 1:
                tx = x + 8
                if tw > w - 15:
                    while tw > w - 20 and len(cell) > 5:
                        cell = cell[:-1]
                        bbox = draw.textbbox((0, 0), cell + "..", font=font_use)
                        tw = bbox[2] - bbox[0]
                    cell += ".."
            else:
                tx = x + (w - tw) // 2
            ty = y + (ROW_HEIGHT - th) // 2
            
            draw.text((tx, ty), cell, font=font_use, fill=BLACK)
            if i > 0:
                draw.line([(x, y), (x, y + ROW_HEIGHT)], fill=GRAY_LINE, width=1)
            x += w
        
        draw.line([(TABLE_X, y + ROW_HEIGHT), (TABLE_X + TABLE_W, y + ROW_HEIGHT)], fill=GRAY_LINE, width=1)
        y += ROW_HEIGHT
    
    # ===== JAMI QATOR =====
    draw.rectangle([TABLE_X, y, TABLE_X + TABLE_W, y + ROW_HEIGHT], fill=(230, 255, 230))
    
    total_dona = sum(p['count'] for p in products if p.get('unit', 'dona') == 'dona')
    total_kg = sum(p['count'] for p in products if p.get('unit') == 'kg')
    
    soni_total = f"{total_dona:g}" if total_dona > 0 else "—"
    ogirlik_total = f"{total_kg:,.2f} kg" if total_kg > 0 else "—"
    
    total_data = ["", "JAMI:", soni_total, ogirlik_total, "", f"{total_sum:,.0f}"]
    
    x = TABLE_X
    for i, (cell, w) in enumerate(zip(total_data, col_widths)):
        if cell:
            bbox = draw.textbbox((0, 0), cell, font=font_header)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = x + 8 if i == 1 else x + (w - tw) // 2
            ty = y + (ROW_HEIGHT - th) // 2
            draw.text((tx, ty), cell, font=font_header, fill=BLACK)
        if i > 0:
            draw.line([(x, y), (x, y + ROW_HEIGHT)], fill=GRAY_LINE, width=1)
        x += w
    
    draw.rectangle([TABLE_X, y, TABLE_X + TABLE_W, y + ROW_HEIGHT], outline=GREEN_HEADER, width=2)
    y += ROW_HEIGHT + 20
    
    # ===== JAMI TO'LOV (kichik, markazda) =====
    jami_text = f"JAMI TO'LOV:  {total_sum:,.0f} so'm"
    bbox = draw.textbbox((0, 0), jami_text, font=font_total_label)
    tw = bbox[2] - bbox[0]
    
    box_w = tw + 50
    box_h = 42
    box_x = (WIDTH - box_w) // 2
    draw.rectangle([box_x, y, box_x + box_w, y + box_h], outline=GREEN_HEADER, width=2)
    draw.text((box_x + 25, y + 9), jami_text, font=font_total_label, fill=GREEN_DARK)
    
    y += box_h + 10
    
    # ===== JORIY QARZ (kichik, markazda) =====
    qarz_text = f"Joriy Qarz:  {balance:,.0f} so'm"
    bbox = draw.textbbox((0, 0), qarz_text, font=font_total_label)
    tw = bbox[2] - bbox[0]
    
    box_w = tw + 50
    box_x = (WIDTH - box_w) // 2
    qarz_color = RED if balance > 0 else GREEN_DARK
    qarz_outline = RED if balance > 0 else GREEN_HEADER
    draw.rectangle([box_x, y, box_x + box_w, y + box_h], outline=qarz_outline, width=2)
    draw.text((box_x + 25, y + 9), qarz_text, font=font_total_label, fill=qarz_color)
    
    y += box_h + 20
    
    # ===== PASTKI CHIZIQ =====
    draw.line([(PADDING, y), (WIDTH - PADDING, y)], fill=GREEN_HEADER, width=2)
    y += 8
    timestamp = datetime.now().strftime("%d.%m.%Y %H:%M")
    draw.text((PADDING, y), f"Chop etilgan: {timestamp}", font=font_tiny, fill=GRAY_TEXT)
    
    y += 25
    
    # Crop
    img = img.crop((0, 0, WIDTH, y))
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', quality=95)
    buffer.seek(0)
    return buffer
