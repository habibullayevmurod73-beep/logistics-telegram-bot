from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu(role="boss"):
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    
    # Barcha foydalanuvchilar uchun to'liq menyu
    kb.row(KeyboardButton(text="📦 Yuk yozish"), KeyboardButton(text="💰 Pul kirimi"))
    kb.row(KeyboardButton(text="📋 Barcha qarzlar"), KeyboardButton(text="✏️ Qarz kiritish"))
    kb.row(KeyboardButton(text="🏢 Yangi firma"), KeyboardButton(text="➕ Yangi mahsulot"))
    kb.row(KeyboardButton(text="📊 Hisobotlar"), KeyboardButton(text="⚙️ Sozlamalar"))
    kb.row(KeyboardButton(text="🔍 Qidirish"), KeyboardButton(text="📥 Yuklab olish"))
    kb.row(KeyboardButton(text="🏆 Reyting"), KeyboardButton(text="💾 Backup"))
    
    if role == "boss":
        # Faqat bosh omborchi omborchilarni boshqaradi
        kb.row(KeyboardButton(text="👷 Omborchilar"), KeyboardButton(text="🔙 Bekor qilish"))
    else:
        kb.row(KeyboardButton(text="🔙 Bekor qilish"))
    
    return kb

def cancel_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton(text="🔙 Bekor qilish"))
    return kb

def get_companies_keyboard(companies):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    for company in companies:
        kb.insert(KeyboardButton(text=company))
    kb.add(KeyboardButton(text="🔙 Bekor qilish"))
    return kb

def get_products_keyboard(products):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    for product in products:
        kb.insert(KeyboardButton(text=product))
    kb.add(KeyboardButton(text="🔙 Bekor qilish"))
    return kb

def drivers_menu_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(KeyboardButton(text="➕ Haydovchi qo'shish"), KeyboardButton(text="📋 Ro'yxat"))
    kb.add(KeyboardButton(text="🔙 Bekor qilish"))
    return kb
