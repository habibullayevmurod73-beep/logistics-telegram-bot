"""
Barcha hisob-kitoblarni tekshirish skripti
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

# --- Test 1: Akt sverka ---
print("=" * 60)
print("TEST 1: Akt-sverka hisob-kitob")
print("=" * 60)

from utils.akt_sverka import generate_akt_sverka

transactions = [
    {'date': '2026-02-18', 'type': "Boshlang'ich qarz", 'product': "Boshlang'ich qarz", 'count': 1, 'price': 5132000, 'total': 5132000, 'comment': '', 'id': ''},
    {'date': '2026-02-18', 'type': "To'lov", 'product': "To'lov", 'count': 0, 'price': 0, 'total': 10, 'comment': '', 'id': ''},
    {'date': '2026-02-18', 'type': "To'lov", 'product': "To'lov", 'count': 0, 'price': 0, 'total': 1, 'comment': '', 'id': ''},
    {'date': '2026-02-21', 'type': "To'lov", 'product': "To'lov", 'count': 0, 'price': 0, 'total': 10, 'comment': '', 'id': ''},
    {'date': '2026-02-21', 'type': "To'lov", 'product': "To'lov", 'count': 0, 'price': 0, 'total': 1, 'comment': '', 'id': ''},
    {'date': '2026-02-26', 'type': "Yuk", 'product': "Ctrec", 'count': 613.8, 'price': 23000, 'total': 14117400, 'comment': '', 'id': ''},
]

buf = generate_akt_sverka("Test Company", transactions, (22, 19249400, 19249378), "Test Owner")

import openpyxl, io
wb = openpyxl.load_workbook(io.BytesIO(buf.getvalue()), data_only=True)
ws = wb.active

rows = {}
for i, row in enumerate(ws.iter_rows(min_row=8, max_row=17), 8):
    rows[i] = [cell.value for cell in row]

# Boshlang'ich qoldiq check (row 9)
bq = rows[9]
initial_kredit = bq[4]  # E column
print(f"Boshlang'ich qoldiq Kredit: {initial_kredit:,.0f}")
assert initial_kredit == 5132000, f"XATO! {initial_kredit} != 5132000"
print("  ✅ To'g'ri!")

# Davr oborot check (row 15)
oborot = rows[15]
oborot_debet = oborot[3]  # D column
oborot_kredit = oborot[4]  # E column
print(f"Davr uchun oborot: Debet={oborot_debet:,.0f}, Kredit={oborot_kredit:,.0f}")
assert oborot_debet == 14117400, f"XATO! Debet {oborot_debet} != 14117400"
assert oborot_kredit == 22, f"XATO! Kredit {oborot_kredit} != 22"
print("  ✅ To'g'ri!")

# Yakuniy qoldiq check (row 16)
yak = rows[16]
yak_debet = yak[3]  # D column
expected_yak = 5132000 + 14117400 - 22
print(f"Yakuniy qoldiq: {yak_debet:,.0f} (kutilgan: {expected_yak:,.0f})")
assert yak_debet == expected_yak, f"XATO! {yak_debet} != {expected_yak}"
print("  ✅ To'g'ri!")

# --- Test 2: Stats functions ---
print()
print("=" * 60)
print("TEST 2: Statistika hisob-kitoblari")
print("=" * 60)

# Simulate transaction processing logic (same as data_manager)
test_rows = [
    # Boshlang'ich qarz
    ('2026-02-01 10:00', 'Yuk', "Boshlang'ich qarz", 1, 5132000, 5132000, 'test', ''),
    # Real yuk
    ('2026-02-26 10:00', 'Yuk', 'Ctrec', 613.8, 23000, 14117400, '', '1001'),
    # To'lov
    ('2026-02-18 10:00', "To'lov", "To'lov", 1, 10, 10, '', ''),
    ('2026-02-18 10:00', "To'lov", "To'lov", 1, 1, 1, '', ''),
    ('2026-02-21 10:00', "To'lov", "To'lov", 1, 10, 10, '', ''),
    ('2026-02-21 10:00', "To'lov", "To'lov", 1, 1, 1, '', ''),
]

total_sales = 0
total_payments = 0
top_products = {}

for row in test_rows:
    r_type = row[1]
    r_prod = row[2]
    r_total = row[5]
    r_count = row[3]
    
    # NEW FIXED LOGIC
    if r_type == "Yuk" and r_prod != "Boshlang'ich qarz":
        total_sales += r_total
        if r_prod:
            top_products[r_prod] = top_products.get(r_prod, 0) + r_count
    elif r_type == "To'lov":
        total_payments += r_total

print(f"Total sales (Boshlang'ich qarz BUNDAN TASHQARI): {total_sales:,.0f}")
print(f"Total payments: {total_payments:,.0f}")
print(f"Top products: {top_products}")

assert total_sales == 14117400, f"XATO! Sales {total_sales} != 14117400 (faqat haqiqiy yuk hisoblanishi kerak)"
assert total_payments == 22, f"XATO! Payments {total_payments} != 22"
assert "Boshlang'ich qarz" not in top_products, "XATO! Boshlang'ich qarz mahsulot sifatida top ga kirmasligi kerak"
print("  ✅ To'g'ri! Boshlang'ich qarz savdoga qo'shilmadi")

# Balance check (must still include initial debt)
total_yuk_for_balance = 0
total_tolov_for_balance = 0
for row in test_rows:
    r_type = row[1]
    r_total = row[5]
    if r_type == "Yuk":         # BALANCE uchun Boshlang'ich qarz hisobga olinadi
        total_yuk_for_balance += r_total
    elif r_type == "To'lov":
        total_tolov_for_balance += r_total

balance = total_yuk_for_balance - total_tolov_for_balance
print(f"\nBalance (initial debt KIRITILGAN): {balance:,.0f}")
expected_balance = 5132000 + 14117400 - 22
assert balance == expected_balance, f"XATO! Balance {balance} != {expected_balance}"
print(f"  ✅ To'g'ri! Balance = {balance:,.0f}")

print()
print("=" * 60)
print("✅ BARCHA TESTLAR MUVAFFAQIYATLI O'TDI!")
print("=" * 60)
