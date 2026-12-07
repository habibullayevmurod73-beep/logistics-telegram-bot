import asyncio
import os
import shutil
from utils import data_manager

USER_ID = 999999
COMPANY_NAME = "TestCompany_Fix"
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

async def main():
    print("--- Test Boshlandi ---")
    
    # 1. Toza muhit yaratish
    print(f"1. {COMPANY_NAME} yaratilmoqda...")
    await data_manager.create_company(USER_ID, COMPANY_NAME, 123456789, "991234567")
    
    comp_path = os.path.join(DATA_DIR, str(USER_ID), COMPANY_NAME)
    trans_file = os.path.join(comp_path, 'transactions.xlsx')
    
    if os.path.exists(trans_file):
        print("   Firma va fayl yaratildi.")
    else:
        print("   XATOLIK: Firma yaratilmadi.")
        return

    # 2. Xatolikni simulyatsiya qilish (faylni o'chirish)
    print("2. transactions.xlsx fayli o'chirilmoqda...")
    os.remove(trans_file)
    
    if not os.path.exists(trans_file):
        print("   Fayl muvaffaqiyatli o'chirildi.")
    else:
        print("   XATOLIK: Fayl o'chirilmay qoldi.")
        return

    # 3. Tranzaksiya qo'shish (Fix ishlashi kerak)
    print("3. Tranzaksiya qo'shishga urinish (Self-healing)...")
    result = await data_manager.add_transaction(
        USER_ID, COMPANY_NAME, "Yuk", "Test Mahsulot", 10, 5000, 50000
    )
    
    if result:
        print(f"   Muvaffaqiyat! Natija: {result}")
    else:
        print("   XATOLIK: Tranzaksiya qo'shilmadi (None qaytdi).")
        return

    # 4. Fayl qayta tiklanganini tekshirish
    if os.path.exists(trans_file):
        print("4. transactions.xlsx fayli qayta tiklandi.")
    else:
        print("4. XATOLIK: transactions.xlsx fayli tiklanmadi.")
        return

    # Tozalash
    # import shutil
    # shutil.rmtree(os.path.join(DATA_DIR, str(USER_ID)))
    print("--- Test Yakunlandi: Muvaffaqiyatli ---")

if __name__ == "__main__":
    asyncio.run(main())
