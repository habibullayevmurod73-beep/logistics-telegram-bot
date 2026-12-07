import sys
import os

try:
    from utils.akt_sverka import generate_akt_sverka
except Exception as e:
    print(f"Error importing: {e}")
    sys.exit(1)

transactions = [
    {'date': '2026-02-18', 'type': "Boshlang'ich qarz", 'product': "Boshlang'ich qarz", 'count': 1, 'price': 5132000, 'total': 5132000, 'comment': '', 'id': 1},
    {'date': '2026-02-18', 'type': "To'lov", 'product': "", 'count': 0, 'price': 0, 'total': 10, 'comment': '', 'id': 2},
    {'date': '2026-02-18', 'type': "To'lov", 'product': "", 'count': 0, 'price': 0, 'total': 1, 'comment': '', 'id': 3},
    {'date': '2026-02-21', 'type': "To'lov", 'product': "", 'count': 0, 'price': 0, 'total': 10, 'comment': '', 'id': 4},
    {'date': '2026-02-21', 'type': "To'lov", 'product': "", 'count': 0, 'price': 0, 'total': 1, 'comment': '', 'id': 5},
    {'date': '2026-02-26', 'type': "Yuk", 'product': "Ctrech", 'count': 613.8, 'price': 23000, 'total': 14117400, 'comment': '', 'id': 6},
]
balance_data = (22, 19249400, 19249378)

buf = generate_akt_sverka("Test Company", transactions, balance_data, "Test Owner")

with open('test_akt.xlsx', 'wb') as f:
    f.write(buf.getvalue())
print("Created test_akt.xlsx")
