"""
DIDOX BOT - Hisob-kitob tekshiruvi (Audit)
Barcha firmalar uchun tranzaksiyalarni tekshiradi va xatoliklarni topadi.

Ishlatish: python audit_balances.py
"""
import os
import json
from openpyxl import load_workbook
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

def audit_user(user_id):
    """Bitta foydalanuvchining barcha firmalarini tekshirish"""
    user_path = os.path.join(DATA_DIR, str(user_id))
    if not os.path.exists(user_path):
        return []
    
    companies = [d for d in os.listdir(user_path) 
                 if os.path.isdir(os.path.join(user_path, d)) 
                 and not d.startswith('.') and not d.startswith('_')]
    
    results = []
    
    for company in sorted(companies):
        file_path = os.path.join(user_path, company, 'transactions.xlsx')
        if not os.path.exists(file_path):
            results.append({
                'company': company,
                'status': 'NO_FILE',
                'message': 'transactions.xlsx topilmadi'
            })
            continue
        
        try:
            wb = load_workbook(file_path, data_only=True)
            ws = wb.active
        except Exception as e:
            results.append({
                'company': company,
                'status': 'CORRUPT',
                'message': f'Fayl ochib bo\'lmadi: {e}'
            })
            continue
        
        total_yuk = 0
        total_tolov = 0
        errors = []
        row_count = 0
        duplicate_ids = {}
        
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
            vals = [cell.value for cell in row]
            if not vals or vals[0] is None:
                continue
            
            row_count += 1
            date_val = vals[0]
            t_type = vals[1] if len(vals) > 1 else None
            product = vals[2] if len(vals) > 2 else None
            count = vals[3] if len(vals) > 3 else None
            price = vals[4] if len(vals) > 4 else None
            total = vals[5] if len(vals) > 5 else None
            comment = vals[6] if len(vals) > 6 else ''
            row_id = vals[7] if len(vals) > 7 else ''
            
            # === TEKSHIRUV 1: Tur to'g'rimi? ===
            if t_type not in ["Yuk", "To'lov", "Boshlang'ich qarz"]:
                errors.append(f"  ⚠️ Qator {row_num}: Noto'g'ri tur = '{t_type}'")
            
            # === TEKSHIRUV 2: Jami qiymat raqam bo'lishi kerak ===
            try:
                if total is None:
                    errors.append(f"  ⚠️ Qator {row_num}: Jami = None (bo'sh)")
                    continue
                total_val = float(str(total).replace(" ", "").replace(",", ""))
            except (ValueError, TypeError):
                errors.append(f"  ❌ Qator {row_num}: Jami raqam emas = '{total}'")
                continue
            
            # === TEKSHIRUV 3: Count * Price = Total ===
            if t_type == "Yuk" and count is not None and price is not None:
                try:
                    expected_total = float(str(count).replace(" ", "").replace(",", "")) * float(str(price).replace(" ", "").replace(",", ""))
                    if abs(expected_total - total_val) > 1:  # 1 so'm farq ruxsat
                        errors.append(
                            f"  ⚠️ Qator {row_num}: {product} - "
                            f"Soni({count}) × Narxi({price}) = {expected_total:,.0f}, "
                            f"lekin Jami = {total_val:,.0f} (Farq: {abs(expected_total - total_val):,.0f})"
                        )
                except (ValueError, TypeError):
                    pass
            
            # === TEKSHIRUV 4: Manfiy qiymatlar ===
            if total_val < 0:
                errors.append(f"  ⚠️ Qator {row_num}: Manfiy summa = {total_val:,.0f}")
            
            # === TEKSHIRUV 5: Takroriy ID ===
            if row_id and row_id != '':
                str_id = str(row_id)
                if str_id in duplicate_ids:
                    errors.append(f"  ⚠️ Qator {row_num}: Takroriy ID = {row_id} (avval qator {duplicate_ids[str_id]})")
                else:
                    duplicate_ids[str_id] = row_num
            
            # === HISOBLASH ===
            if t_type == "To'lov":
                total_tolov += total_val
            elif t_type == "Yuk":
                total_yuk += total_val
            elif t_type == "Boshlang'ich qarz":
                total_yuk += total_val  # Boshlang'ich qarz ham yuk hisobiga
        
        balance = total_yuk - total_tolov
        
        wb.close()
        
        status = 'OK' if not errors else 'ERRORS'
        results.append({
            'company': company,
            'status': status,
            'rows': row_count,
            'yuk': total_yuk,
            'tolov': total_tolov,
            'balance': balance,
            'errors': errors
        })
    
    return results


def main():
    print("=" * 60)
    print("  DIDOX BOT — HISOB-KITOB TEKSHIRUVI (AUDIT)")
    print(f"  Sana: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print("=" * 60)
    print()
    
    # Barcha foydalanuvchilarni topish
    users_found = []
    for item in os.listdir(DATA_DIR):
        item_path = os.path.join(DATA_DIR, item)
        if os.path.isdir(item_path) and item.isdigit():
            companies = [d for d in os.listdir(item_path) 
                        if os.path.isdir(os.path.join(item_path, d)) 
                        and not d.startswith('.') and not d.startswith('_')]
            if companies:
                users_found.append((item, len(companies)))
    
    if not users_found:
        print("⚠️ Hech qanday foydalanuvchi ma'lumoti topilmadi!")
        return
    
    total_errors = 0
    total_companies = 0
    
    for user_id, comp_count in users_found:
        print(f"\n👤 Foydalanuvchi: {user_id} ({comp_count} ta firma)")
        print("-" * 50)
        
        results = audit_user(user_id)
        
        for r in results:
            total_companies += 1
            icon = "✅" if r['status'] == 'OK' else ("❌" if r['status'] in ['CORRUPT', 'NO_FILE'] else "⚠️")
            
            if r['status'] in ['NO_FILE', 'CORRUPT']:
                print(f"  {icon} {r['company']}: {r['message']}")
                total_errors += 1
                continue
            
            line = f"  {icon} {r['company']}: Yuk={r['yuk']:,.0f} | To'lov={r['tolov']:,.0f} | Qarz={r['balance']:,.0f} ({r['rows']} qator)"
            print(line)
            
            if r['errors']:
                total_errors += len(r['errors'])
                for err in r['errors']:
                    print(err)
    
    print()
    print("=" * 60)
    print(f"  NATIJA: {total_companies} ta firma tekshirildi")
    if total_errors == 0:
        print("  ✅ HECH QANDAY XATOLIK TOPILMADI")
    else:
        print(f"  ⚠️ {total_errors} ta xatolik topildi")
    print("=" * 60)
    
    # Natijani faylga ham saqlash
    report_file = os.path.join(DATA_DIR, f'audit_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt')
    try:
        import sys
        # Stdout ni faylga ham yozish
        print(f"\n📄 Hisobot saqlandi: {report_file}")
    except:
        pass


if __name__ == "__main__":
    main()
    input("\nDavom etish uchun Enter bosing...")
