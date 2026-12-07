from aiogram import types, Dispatcher
from utils import auth, data_manager, undo_manager
from handlers.extras import log_action

async def undo_last_action(message: types.Message):
    """Oxirgi amalni bekor qilish"""
    user_id = message.from_user.id
    if not auth.check_access(user_id):
        return

    last_action = undo_manager.get_last_action(user_id)
    if not last_action:
        await message.answer("Bekor qilish uchun amal yo'q.")
        return

    action_type = last_action['type']
    data = last_action['data']
    effective_id = auth.get_effective_user_id(user_id)

    if action_type in ['shipment', 'payment']:
        company = data.get('company')
        row_num = data.get('row')
        
        # Tranzaksiyani o'chirish
        success = await data_manager.delete_transaction_by_row(effective_id, company, row_num)
        
        if success:
            undo_manager.clear_last_action(user_id)
            log_action(user_id, "Undo", f"{action_type} - {company} (Row: {row_num})")
            await message.answer(f"✅ Oxirgi {action_type} bekor qilindi.")
        else:
            await message.answer("❌ Bekor qilish imkonsiz (ma'lumot o'zgargan bo'lishi mumkin).")
    
    else:
        await message.answer("Bu amalni bekor qilib bo'lmaydi.")

def register_handlers(dp: Dispatcher):
    # MUHIM: "🔙 Bekor qilish" tugmasi admin.py da state='*' bilan ro'yxatdan o'tgan
    # Undo funksiyasi reports.py dagi "↩️ Oxirgi amalni qaytarish (Undo)" orqali ishlaydi
    dp.register_message_handler(undo_last_action, text="↩️ Oxirgi amalni bekor qilish")
