import asyncio
import os
import shutil
from utils import data_manager

USER_ID = 999999
COMPANY_NAME = "TestCompany_Corrupt"
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

async def main():
    print("--- Test Boshlandi (Corrupted File) ---")
    
    # 1. Toza muhit yaratish
    print(f"1. {COMPANY_NAME} yaratilmoqda...")
    await data_manager.create_company(USER_ID, COMPANY_NAME, 123456789, "991234567")
    
    comp_path = os.path.join(DATA_DIR, str(USER_ID), COMPANY_NAME)
    trans_file = os.path.join(comp_path, 'transactions.xlsx')
    
    # 2. Faylni buzish (0 bayt yoki content yozish)
    print("2. transactions.xlsx fayli buzilmoqda (0 bayt)...")
    with open(trans_file, 'w') as f:
        f.write("") # Empty content
    
    print(f"   Fayl hajmi: {os.path.getsize(trans_file)} bytes")

    # 3. Tranzaksiya qo'shish (Self-healing ishlashi kerak)
    print("3. Tranzaksiya qo'shishga urinish...")
    result = await data_manager.add_transaction(
        USER_ID, COMPANY_NAME, "Yuk", "Test Mahsulot", 10, 5000, 50000
    )
    
    if result:
        print(f"   Muvaffaqiyat! Natija: {result}")
    else:
        print("   XATOLIK: Tranzaksiya qo'shilmadi (None qaytdi).")
        return

    # 4. Fayl yangilanganini va backup olinganini tekshirish
    if os.path.exists(trans_file) and os.path.getsize(trans_file) > 0:
        print("4. transactions.xlsx fayli yangilandi.")
    else:
        print("4. XATOLIK: transactions.xlsx fayli tiklanmadi.")
        return
        
    # Backup fayl borligini tekshirish
    backups = [f for f in os.listdir(comp_path) if f.endswith('.bak')]
    if len(backups) > 0:
        print(f"5. Backup fayl topildi: {backups[0]}")
    else:
        print("5. XATOLIK: Backup fayl yaratilmadi.")

    print("--- Test Yakunlandi: Muvaffaqiyatli ---")

if __name__ == "__main__":
    asyncio.run(main())
