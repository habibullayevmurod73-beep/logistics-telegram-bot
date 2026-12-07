import asyncio
import os
import shutil
from utils import data_manager

USER_ID = 999999
COMPANY_NAME = "TestCompany_NoDir"
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

async def main():
    print("--- Papka Yo'q Testi Boshlandi ---")
    
    # 1. Toza muhit (Papka bo'lmasligi kerak)
    comp_path = os.path.join(DATA_DIR, str(USER_ID), COMPANY_NAME)
    if os.path.exists(comp_path):
        shutil.rmtree(comp_path)
    
    print(f"1. {COMPANY_NAME} papkasi yo'qligi tekshirilmoqda...")
    if not os.path.exists(comp_path):
        print("   Papka yo'q (Kutilgan holat).")
    
    # 2. Add transaction chaqiramiz (Bu papkani yaratishi kerak)
    print("2. Tranzaksiya qo'shishga urinish...")
    result = await data_manager.add_transaction(
        USER_ID, COMPANY_NAME, "To'lov", "To'lov", 1, 100000, 100000
    )
    
    if result:
        print(f"   Muvaffaqiyat! ID: {result[0]}")
    else:
        print("   XATOLIK: None qaytdi.")

    # 3. Papka va fayl tekshirish
    if os.path.exists(comp_path):
        print("3. Papka avtomatik yaratildi.")
    else:
        print("3. Papka yaratilmadi.")
        
    trans_file = os.path.join(comp_path, 'transactions.xlsx')
    if os.path.exists(trans_file):
        print("4. Fayl yaratildi.")
    else:
        print("4. Fayl yaratilmadi.")

    print("--- Test Yakunlandi ---")

if __name__ == "__main__":
    asyncio.run(main())
