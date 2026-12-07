"""
Akt Sverka (Dalolatnoma) — O'zaro hisob-kitoblar solishtirish hujjati
Professional Excel formatida eksport qilish
"""
import os
import io
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


def generate_akt_sverka(company_name, transactions, balance_data, owner_name="", company_config=None,
                        date_from=None, date_to=None):
    """
    Akt sverka Excel hujjatini yaratish
    
    Args:
        company_name: Firma nomi
        transactions: Tranzaksiyalar ro'yxati [{'date', 'type', 'product', 'count', 'price', 'total', 'comment', 'id'}]
        balance_data: (kirim, chiqim, qarz) tuple
        owner_name: Bot egasi korxona nomi
        company_config: Firma config dict (telegram_id, phone, etc.)
    """
    # --- Sana filtri ---
    if date_from or date_to:
        filtered = []
        for t in transactions:
            t_is_initial = (t.get('type') == "Boshlang'ich" or
                            t.get('product') == "Boshlang'ich qarz" or
                            t.get('type') == "Boshlang'ich qarz")
            if t_is_initial:  # Boshlang'ich qoldiqni har doim saqlaymiz
                filtered.append(t)
                continue
            try:
                raw_date = str(t.get('date', '')).split()[0]
                t_dt = None
                for fmt in ['%Y-%m-%d', '%d.%m.%Y']:
                    try:
                        t_dt = datetime.strptime(raw_date, fmt)
                        break
                    except:
                        pass
                if t_dt is None:
                    continue
                if date_from and t_dt.date() < date_from.date():
                    continue
                if date_to and t_dt.date() > date_to.date():
                    continue
                filtered.append(t)
            except:
                filtered.append(t)
        transactions = filtered

    wb = Workbook()
    ws = wb.active
    ws.title = "Akt sverka"
    
    # Sahifa sozlamalari
    ws.sheet_properties.pageSetUpPr = None
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    
    # Ustun kengliklari
    col_widths = {
        'A': 5,   # №
        'B': 13,  # Sana
        'C': 30,  # Hujjat
        'D': 18,  # Debet
        'E': 18,  # Kredit
        'F': 3,   # Bo'sh
        'G': 5,   # №
        'H': 13,  # Sana
        'I': 30,  # Hujjat
        'J': 18,  # Debet
        'K': 18,  # Kredit
    }
    for col, width in col_widths.items():
        ws.column_dimensions[col].width = width
    
    # Stillar
    title_font = Font(name='Times New Roman', size=16, bold=True, underline='single')
    subtitle_font = Font(name='Times New Roman', size=11)
    header_font = Font(name='Times New Roman', size=10, bold=True)
    data_font = Font(name='Times New Roman', size=9)
    bold_font = Font(name='Times New Roman', size=9, bold=True)
    small_font = Font(name='Times New Roman', size=8)
    
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left = Alignment(horizontal='left', vertical='center', wrap_text=True)
    right = Alignment(horizontal='right', vertical='center')
    
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    header_fill = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
    
    # ===== SARLAVHA =====
    row = 1
    ws.merge_cells('A1:K1')
    cell = ws['A1']
    cell.value = "Akt sverka"
    cell.font = title_font
    cell.alignment = center
    
    row = 2
    # Sanani aniqlash
    today = datetime.now()
    
    # Eng eski va eng yangi tranzaksiya sanalarini topish
    dates = []
    for t in transactions:
        try:
            if isinstance(t.get('date'), str):
                for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%Y-%m-%d %H:%M:%S']:
                    try:
                        dates.append(datetime.strptime(t['date'].split()[0], fmt.split()[0]))
                        break
                    except:
                        continue
        except:
            pass
    
    if dates:
        start_date = min(dates).strftime('%d.%m.%Y')
        end_date = max(dates).strftime('%d.%m.%Y')
    else:
        start_date = "01.01." + str(today.year)
        end_date = today.strftime('%d.%m.%Y')
    
    ws.merge_cells('A2:K2')
    cell = ws['A2']
    cell.value = f"O'zaro hisob-kitoblar solishtirish dalolatnomasi: {start_date} — {end_date}"
    cell.font = subtitle_font
    cell.alignment = center
    
    row = 3
    ws.merge_cells('A3:K3')
    cell = ws['A3']
    cell.value = f'"{owner_name}" va "{company_name}" o\'rtasida'
    cell.font = subtitle_font
    cell.alignment = center
    
    row = 5
    ws.merge_cells('A5:K5')
    cell = ws['A5']
    cell.value = (
        f'Biz, "{owner_name}" bir tomondan, va "{company_name}" '
        f'ikkinchi tomondan, ushbu dalolatnomani tuzdik. '
        f'O\'zaro hisob-kitoblar holati quyidagicha:'
    )
    cell.font = Font(name='Times New Roman', size=9)
    cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    ws.row_dimensions[5].height = 35
    
    # ===== JADVAL SARLAVHASI =====
    row = 7
    
    # Chap tomon sarlavha
    ws.merge_cells('A7:E7')
    cell = ws['A7']
    cell.value = f'"{owner_name}" ma\'lumotlari bo\'yicha, so\'m'
    cell.font = header_font
    cell.alignment = center
    cell.border = thin_border
    cell.fill = header_fill
    for c in ['B7', 'C7', 'D7', 'E7']:
        ws[c].border = thin_border
        ws[c].fill = header_fill
    
    # O'ng tomon sarlavha
    ws.merge_cells('G7:K7')
    cell = ws['G7']
    cell.value = f'"{company_name}" ma\'lumotlari bo\'yicha, so\'m'
    cell.font = header_font
    cell.alignment = center
    cell.border = thin_border
    cell.fill = header_fill
    for c in ['H7', 'I7', 'J7', 'K7']:
        ws[c].border = thin_border
        ws[c].fill = header_fill
    
    # F ustuni bo'sh
    ws['F7'].value = ""
    
    # Ustun sarlavhalari
    row = 8
    headers_left = ['№', 'Sana', 'Hujjat', 'Debet', 'Kredit']
    headers_right = ['№', 'Sana', 'Hujjat', 'Debet', 'Kredit']
    
    for i, h in enumerate(headers_left):
        col = chr(65 + i)  # A-E
        cell = ws[f'{col}{row}']
        cell.value = h
        cell.font = header_font
        cell.alignment = center
        cell.border = thin_border
        cell.fill = header_fill
    
    ws[f'F{row}'].value = ""
    
    for i, h in enumerate(headers_right):
        col = chr(71 + i)  # G-K
        cell = ws[f'{col}{row}']
        cell.value = h
        cell.font = header_font
        cell.alignment = center
        cell.border = thin_border
        cell.fill = header_fill
    
    # ===== BOSHLANG'ICH QOLDIQ =====
    row = 9
    ws.merge_cells(f'A{row}:C{row}')
    cell = ws[f'A{row}']
    cell.value = "Boshlang'ich qoldiq"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    for c in [f'B{row}', f'C{row}', f'D{row}', f'E{row}']:
        ws[c].border = thin_border
    
    ws[f'F{row}'].value = ""
    
    ws.merge_cells(f'G{row}:I{row}')
    cell = ws[f'G{row}']
    cell.value = "Boshlang'ich qoldiq"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    for c in [f'H{row}', f'I{row}', f'J{row}', f'K{row}']:
        ws[c].border = thin_border
    
    # Boshlang'ich qarzni topish (yangi: type='Boshlang'ich', eski: type='Yuk'+product='Boshlang'ich qarz')
    initial_debt = 0
    first_trx = None
    for t in transactions:
        is_initial = (t.get('type') == "Boshlang'ich" or
                      t.get('product') == "Boshlang'ich qarz" or
                      t.get('type') == "Boshlang'ich qarz")
        if is_initial:
            initial_debt += abs(t.get('total', 0) or 0)
            first_trx = t
    
    if initial_debt > 0:
        # Boshlang'ich qoldiq — Debet (D9) ustunida ko'rsatiladi:
        # Bizning tomon (chap): firma BIZGA qarzdor = DEBET tomoni (D ustuni)
        ws[f'D{row}'].value = initial_debt
        ws[f'D{row}'].font = bold_font
        ws[f'D{row}'].alignment = right
        ws[f'D{row}'].number_format = '#,##0.00'
        
        # Firma tomoni (o'ng tomon): ular BIZGA qarzdor = KREDIT ustunida (K ustun)
        ws[f'K{row}'].value = initial_debt
        ws[f'K{row}'].font = bold_font
        ws[f'K{row}'].alignment = right
        ws[f'K{row}'].number_format = '#,##0.00'
    
    # ===== TRANZAKSIYALAR =====
    row = 10
    num = 1
    total_debet = 0
    total_kredit = 0
    
    for t in transactions:
        product = t.get('product', '')
        t_is_initial = (product == "Boshlang'ich qarz" or
                        t.get('type') == "Boshlang'ich qarz" or
                        t.get('type') == "Boshlang'ich")
        if t_is_initial:
            continue  # Boshlang'ich qarz — alohida satrda ko'rsatiladi
        
        t_type = t.get('type', '')
        t_date = t.get('date', '')
        t_total = t.get('total', 0)
        t_product = t.get('product', '')
        t_count = t.get('count', 0)
        
        # Sana formatlash
        date_str = ""
        if isinstance(t_date, str) and t_date:
            try:
                for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%Y-%m-%d %H:%M:%S']:
                    try:
                        dt = datetime.strptime(t_date.split()[0], fmt.split()[0])
                        date_str = dt.strftime('%d.%m.%Y')
                        break
                    except:
                        continue
            except:
                date_str = t_date
        
        # Hujjat nomi
        if t_type == "Yuk":
            doc_name = f"Yuk — {t_product}"
            if t_count:
                doc_name += f" ({t_count})"
        elif t_type == "To'lov":
            doc_name = f"To'lov qabul qilindi"
        else:
            doc_name = f"{t_type} — {t_product}"
        
        # CHAP TOMON
        ws[f'A{row}'].value = num
        ws[f'A{row}'].font = data_font
        ws[f'A{row}'].alignment = center
        ws[f'A{row}'].border = thin_border
        
        ws[f'B{row}'].value = date_str
        ws[f'B{row}'].font = data_font
        ws[f'B{row}'].alignment = center
        ws[f'B{row}'].border = thin_border
        
        ws[f'C{row}'].value = doc_name
        ws[f'C{row}'].font = data_font
        ws[f'C{row}'].alignment = left
        ws[f'C{row}'].border = thin_border
        
        # Debet (Yuk = debet, To'lov = kredit)
        if t_type == "Yuk":
            ws[f'D{row}'].value = abs(t_total)
            ws[f'D{row}'].number_format = '#,##0.00'
            total_debet += abs(t_total)
        ws[f'D{row}'].font = data_font
        ws[f'D{row}'].alignment = right
        ws[f'D{row}'].border = thin_border
        
        if t_type == "To'lov":
            ws[f'E{row}'].value = abs(t_total)
            ws[f'E{row}'].number_format = '#,##0.00'
            total_kredit += abs(t_total)
        ws[f'E{row}'].font = data_font
        ws[f'E{row}'].alignment = right
        ws[f'E{row}'].border = thin_border
        
        ws[f'F{row}'].value = ""
        
        # O'NG TOMON (aynan bir xil)
        ws[f'G{row}'].value = num
        ws[f'G{row}'].font = data_font
        ws[f'G{row}'].alignment = center
        ws[f'G{row}'].border = thin_border
        
        ws[f'H{row}'].value = date_str
        ws[f'H{row}'].font = data_font
        ws[f'H{row}'].alignment = center
        ws[f'H{row}'].border = thin_border
        
        ws[f'I{row}'].value = doc_name
        ws[f'I{row}'].font = data_font
        ws[f'I{row}'].alignment = left
        ws[f'I{row}'].border = thin_border
        
        if t_type == "To'lov":
            ws[f'J{row}'].value = abs(t_total)
            ws[f'J{row}'].number_format = '#,##0.00'
        ws[f'J{row}'].font = data_font
        ws[f'J{row}'].alignment = right
        ws[f'J{row}'].border = thin_border
        
        if t_type == "Yuk":
            ws[f'K{row}'].value = abs(t_total)
            ws[f'K{row}'].number_format = '#,##0.00'
        ws[f'K{row}'].font = data_font
        ws[f'K{row}'].alignment = right
        ws[f'K{row}'].border = thin_border
        
        num += 1
        row += 1
    
    # ===== JAMI OBOROT =====
    ws.merge_cells(f'A{row}:C{row}')
    cell = ws[f'A{row}']
    cell.value = "Davr uchun oborot"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    for c in [f'B{row}', f'C{row}']:
        ws[c].border = thin_border
    
    ws[f'D{row}'].value = total_debet
    ws[f'D{row}'].font = bold_font
    ws[f'D{row}'].alignment = right
    ws[f'D{row}'].number_format = '#,##0.00'
    ws[f'D{row}'].border = thin_border
    
    # FIX: Davr oborotida faqat davr ichidagi to'lovlarni ko'rsatamiz (initial_debt QOLDIRILMAYDI)
    ws[f'E{row}'].value = total_kredit
    ws[f'E{row}'].font = bold_font
    ws[f'E{row}'].alignment = right
    ws[f'E{row}'].number_format = '#,##0.00'
    ws[f'E{row}'].border = thin_border
    
    ws[f'F{row}'].value = ""
    
    ws.merge_cells(f'G{row}:I{row}')
    cell = ws[f'G{row}']
    cell.value = "Davr uchun oborot"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    for c in [f'H{row}', f'I{row}']:
        ws[c].border = thin_border
    
    # FIX: O'ng tomon uchun ham faqat davr to'lovlarini ko'rsatamiz
    ws[f'J{row}'].value = total_kredit
    ws[f'J{row}'].font = bold_font
    ws[f'J{row}'].alignment = right
    ws[f'J{row}'].number_format = '#,##0.00'
    ws[f'J{row}'].border = thin_border
    
    ws[f'K{row}'].value = total_debet
    ws[f'K{row}'].font = bold_font
    ws[f'K{row}'].alignment = right
    ws[f'K{row}'].number_format = '#,##0.00'
    ws[f'K{row}'].border = thin_border
    
    row += 1
    
    # ===== YAKUNIY QOLDIQ =====
    # To'g'ri formula:
    # Yakuniy qoldiq = Boshlang'ich qoldiq + Davr yuklar - Davr to'lovlar
    # Bunda:
    #   initial_debt  — davr boshidagi qarz (Boshlang'ich qoldiq, Debet tomoni)
    #   total_debet   — davr ichidagi FAQAT Yuk tranzaksiyalar summasi
    #   total_kredit  — davr ichidagi FAQAT To'lov tranzaksiyalar summasi
    yakuniy_qoldiq = initial_debt + total_debet - total_kredit
    
    ws.merge_cells(f'A{row}:C{row}')
    cell = ws[f'A{row}']
    cell.value = "Yakuniy qoldiq"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    cell.fill = header_fill
    for c in [f'B{row}', f'C{row}', f'D{row}', f'E{row}']:
        ws[c].border = thin_border
        ws[c].fill = header_fill
    
    # Yakuniy qoldiq musbat = firma BIZGA qarzdor = DEBET (D ustuni, bizning tomon)
    # Yakuniy qoldiq manfiy = biz firmaga avans berdik = KREDIT (E ustuni, bizning tomon)
    if yakuniy_qoldiq > 0:
        ws[f'D{row}'].value = yakuniy_qoldiq
    elif yakuniy_qoldiq < 0:
        ws[f'E{row}'].value = abs(yakuniy_qoldiq)
    ws[f'D{row}'].font = bold_font
    ws[f'D{row}'].alignment = right
    ws[f'D{row}'].number_format = '#,##0.00'
    ws[f'E{row}'].font = bold_font
    ws[f'E{row}'].alignment = right
    ws[f'E{row}'].number_format = '#,##0.00'
    
    ws[f'F{row}'].value = ""
    
    ws.merge_cells(f'G{row}:I{row}')
    cell = ws[f'G{row}']
    cell.value = "Yakuniy qoldiq"
    cell.font = bold_font
    cell.alignment = left
    cell.border = thin_border
    cell.fill = header_fill
    for c in [f'H{row}', f'I{row}', f'J{row}', f'K{row}']:
        ws[c].border = thin_border
        ws[c].fill = header_fill
    
    # Firma tomoni (o'ng): musbat qoldiq = ular BIZGA qarzdor = KREDIT (K ustuni)
    # Manfiy qoldiq = biz avans berdik = DEBET (J ustuni)
    if yakuniy_qoldiq > 0:
        ws[f'K{row}'].value = yakuniy_qoldiq
    elif yakuniy_qoldiq < 0:
        ws[f'J{row}'].value = abs(yakuniy_qoldiq)
    ws[f'J{row}'].font = bold_font
    ws[f'J{row}'].alignment = right
    ws[f'J{row}'].number_format = '#,##0.00'
    ws[f'K{row}'].font = bold_font
    ws[f'K{row}'].alignment = right
    ws[f'K{row}'].number_format = '#,##0.00'
    
    row += 2
    
    # ===== QARZ HAQIDA XULOSA =====
    ws.merge_cells(f'A{row}:E{row}')
    cell = ws[f'A{row}']
    if yakuniy_qoldiq > 0:
        cell.value = (
            f'"{owner_name}" ma\'lumotlari bo\'yicha\n'
            f'{end_date} holatiga "{company_name}"ning '
            f'qarzi {yakuniy_qoldiq:,.2f} so\'m.'
        )
    else:
        cell.value = (
            f'"{owner_name}" ma\'lumotlari bo\'yicha\n'
            f'{end_date} holatiga qarz yo\'q.'
        )
    cell.font = Font(name='Times New Roman', size=9)
    cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    ws.row_dimensions[row].height = 40
    
    ws.merge_cells(f'G{row}:K{row}')
    cell = ws[f'G{row}']
    if yakuniy_qoldiq > 0:
        cell.value = (
            f'"{company_name}" ma\'lumotlari bo\'yicha\n'
            f'{end_date} holatiga "{owner_name}"ga '
            f'qarzi {yakuniy_qoldiq:,.2f} so\'m.'
        )
    else:
        cell.value = (
            f'"{company_name}" ma\'lumotlari bo\'yicha\n'
            f'{end_date} holatiga qarz yo\'q.'
        )
    cell.font = Font(name='Times New Roman', size=9)
    cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    ws.row_dimensions[row].height = 40
    
    row += 2
    
    # ===== IMZOLAR =====
    ws.merge_cells(f'A{row}:E{row}')
    cell = ws[f'A{row}']
    cell.value = f'"{owner_name}" dan'
    cell.font = Font(name='Times New Roman', size=10)
    
    ws.merge_cells(f'G{row}:K{row}')
    cell = ws[f'G{row}']
    cell.value = f'"{company_name}" dan'
    cell.font = Font(name='Times New Roman', size=10)
    
    row += 1
    ws[f'A{row}'].value = "Direktor"
    ws[f'A{row}'].font = Font(name='Times New Roman', size=10)
    ws[f'G{row}'].value = "Direktor"
    ws[f'G{row}'].font = Font(name='Times New Roman', size=10)
    
    row += 2
    ws[f'A{row}'].value = "________________"
    ws[f'A{row}'].font = Font(name='Times New Roman', size=10)
    ws[f'C{row}'].value = f"( ________________ )"
    ws[f'C{row}'].font = Font(name='Times New Roman', size=10)
    
    ws[f'G{row}'].value = "________________"
    ws[f'G{row}'].font = Font(name='Times New Roman', size=10)
    ws[f'I{row}'].value = f"( ________________ )"
    ws[f'I{row}'].font = Font(name='Times New Roman', size=10)
    
    row += 2
    ws[f'A{row}'].value = "M.O'."
    ws[f'A{row}'].font = Font(name='Times New Roman', size=10, bold=True)
    ws[f'G{row}'].value = "M.O'."
    ws[f'G{row}'].font = Font(name='Times New Roman', size=10, bold=True)
    
    # Fayl yaratish
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    
    # Bir xil raqamlar caption uchun ham qaytariladi
    stats = {
        'initial_debt': initial_debt,
        'period_debet': total_debet,
        'period_kredit': total_kredit,
        'yakuniy_qoldiq': yakuniy_qoldiq,
        'total_yuk': initial_debt + total_debet,   # Caption uchun umumiy yuk
        'total_tolov': total_kredit,               # Caption uchun umumiy to'lov
    }
    return buf, stats
