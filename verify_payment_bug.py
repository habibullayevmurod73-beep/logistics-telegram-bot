import asyncio
import os
from utils import data_manager

USER_ID = 999999
COMPANY_NAME = "TestCompany_Pay"
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

async def main():
    print("--- To'lov Testi Boshlandi ---")
    
    # 1. Toza muhit
    await data_manager.create_company(USER_ID, COMPANY_NAME, 123456789, "991234567")
    comp_path = os.path.join(DATA_DIR, str(USER_ID), COMPANY_NAME)
    trans_file = os.path.join(comp_path, 'transactions.xlsx')
    
    # 2. Faylni buzish (0 bayt) - xuddi shipment dagi kabi
    print("2. transactions.xlsx fayli buzilmoqda (0 bayt)...")
    with open(trans_file, 'w') as f:
        f.write("") 
        
    # 3. To'lov qo'shishga urinish
    print("3. To'lov qo'shishga urinish...")
    result = await data_manager.add_transaction(
        USER_ID, COMPANY_NAME, "To'lov", "To'lov", 1, 100000, 100000
    )
    
    if result:
        print(f"   Muvaffaqiyat! ID: '{result[0]}'")
        print("   Handler Logic Check: IF RESULT -> TRUE (CORRECT)")
    else:
        print("   XATOLIK: None qaytdi.")
        print("   Handler Logic Check: IF RESULT -> FALSE (FAILURE)")

    # 4. Fayl holatini tekshirish
    if os.path.exists(trans_file) and os.path.getsize(trans_file) > 0:
        print("4. Fayl tiklandi.")
    else:
        print("4. Fayl tiklanmadi.")

    print("--- Test Yakunlandi ---")

if __name__ == "__main__":
    asyncio.run(main())
