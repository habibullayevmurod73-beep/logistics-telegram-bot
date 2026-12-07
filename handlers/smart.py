from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from utils import data_manager, auth, voice_handler
from keyboards import default as kb
from states import NewShipment, NewPayment
from datetime import datetime
import os
import logging

# Ensure logger
logger = logging.getLogger(__name__)

async def check_user_access(message: types.Message):
    if not auth.check_access(message.from_user.id):
        return False
    return True

async def handle_voice_message(message: types.Message, state: FSMContext):
    if not await check_user_access(message): return
    
    # Notify processing
    status_msg = await message.reply("🎤 Ovozli xabar tahlil qilinmoqda...")
    
    # Download
    try:
        voice = await message.voice.get_file()
        ogg_path = f"voice_{message.voice.file_id}.ogg"
        wav_path = f"voice_{message.voice.file_id}.wav"
        
        await message.voice.download(ogg_path)
    except Exception as e:
        await status_msg.edit_text(f"Xatolik: {e}")
        return
    
    # Convert
    if voice_handler.convert_ogg_to_wav(ogg_path, wav_path):
        # Recognize
        text = voice_handler.recognize_audio(wav_path)
        
        # Cleanup
        try:
            os.remove(ogg_path)
            os.remove(wav_path)
        except: pass
        
        if text and text != "ERROR_API":
            await status_msg.edit_text(f"🗣 <b>Matn:</b> {text}", parse_mode="HTML")
            
            # Parsing
            user_id = message.from_user.id
            effective_id = auth.get_effective_user_id(user_id)
            companies = data_manager.get_companies(effective_id)
            products = data_manager.get_products(effective_id)
            
            parsed = voice_handler.parse_command(text, list(companies), list(products.keys()))
            
            # If nothing found
            if not parsed['company'] and not parsed['product']:
                await message.answer("⚠️ Aniq ma'lumot topilmadi.\n\nNamuna: 'Akfa firmaga 50 ta gipsokarton'")
                return

            # Start State
            async with state.proxy() as data:
                data.clear()
                
                # Logic to fill data
                if parsed['company']: data['company'] = parsed['company']
                if parsed['product']: 
                    data['product'] = parsed['product'] # Keep for legacy check? No, use current_product consistent with shipment.py
                    # Shipment.py uses 'current_product'. Admin.py logic used both (mixed).
                    # I will standardize on 'current_product' if shipment type.
                    data['price'] = products.get(parsed['product'], {}).get('price', 0)
                if parsed['count']: data['count'] = parsed['count']
                
            # Decisions
            if parsed['type'] == 'payment':
                 # --- HANDLE PAYMENT ---
                 if parsed['company'] and parsed['amount']:
                     # Auto execute payment
                     amount = parsed['amount']
                     company = parsed['company']
                     
                     res = await data_manager.add_transaction(effective_id, company, "To'lov", "To'lov", 1, amount, amount)
                     
                     if res:
                         _, _, balance = await data_manager.get_balance(effective_id, company)
                         await message.answer(f"✅ {company} dan {amount:,.0f} so'm qabul qilindi.\nQarz: {balance:,.0f}")
                         
                         # Notify
                         cid = data_manager.get_company_id(effective_id, company)
                         if cid:
                             try:
                                 msg_text = (
                                     f"💰 <b>To'lov qabul qilindi!</b>\n\n"
                                     f"Summa: {amount:,.0f} UZS\n"
                                     f"Sana: {datetime.now().strftime('%d.%m.%Y')}\n\n"
                                     f"<b>Qolgan qarz: {balance:,.0f} UZS</b>"
                                 )
                                 await message.bot.send_message(cid, msg_text, parse_mode="HTML")
                             except Exception as e:
                                 logger.error(f"Notify error: {e}")
                     else:
                         await message.answer("Xatolik.")
                 
                 elif parsed['company']:
                     # Company found, amount missing
                     await NewPayment.enter_amount.set()
                     async with state.proxy() as data: data['company'] = parsed['company']
                     await message.answer(f"💰 {parsed['company']} dan qancha pul keldi?", reply_markup=kb.cancel_keyboard())
                 else:
                     # Nothing found
                     await message.answer("⚠️ Tushunarsiz. 'Akfa 100 ming to'ladi' deb ayting.")

            elif parsed['type'] == 'shipment':
                # --- HANDLE SHIPMENT ---
                async with state.proxy() as data:
                    if 'products' not in data: data['products'] = []
                    
                    if parsed['company']: data['company'] = parsed['company']
                    
                    if parsed['product']: 
                        data['current_product'] = parsed['product']
                        # Fetch correct price
                        comp = data.get('company')
                        if comp:
                             data['current_price'] = data_manager.get_product_price(effective_id, comp, parsed['product'])
                        else:
                             data['current_price'] = products.get(parsed['product'], {}).get('price', 0)
                        data['current_unit'] = products.get(parsed['product'], {}).get('unit', 'dona')

                    if parsed['count']: 
                        data['count'] = parsed['count']
                
                # Check what is missing
                async with state.proxy() as data:
                    if not data.get('company'):
                         await NewShipment.select_company.set()
                         await message.answer(f"🏢 Firma topilmadi. Qaysi firmaga?", reply_markup=kb.get_companies_keyboard(companies))
                    elif not data.get('current_product'):
                         await NewShipment.select_product.set()
                         await message.answer(f"📦 {data.get('company')}ga nima yozamiz?", reply_markup=kb.get_products_keyboard(list(products.keys())))
                    elif not data.get('count'):
                         await NewShipment.enter_count.set()
                         await message.answer(f"🔢 {data.get('company')} - {data.get('current_product')}. Nechta?", reply_markup=kb.cancel_keyboard())
                    else:
                        # ALL FOUND
                        count = data['count']
                        price = data['current_price']
                        total = count * price
                        
                        product_info = {
                            'name': data['current_product'],
                            'count': count,
                            'price': price,
                            'unit': data['current_unit'],
                            'total': total
                        }
                        data['products'].append(product_info)
                        
                        msg = f"✅ Qo'shildi: {product_info['name']} - {count} {product_info['unit']}\n"
                        msg += f"Jami: {total:,.0f} UZS\n\n"
                        
                        summary = f"🏢 Firma: {data['company']}\n\n📦 Mahsulotlar:\n"
                        for i, p in enumerate(data['products'], 1):
                            summary += f"{i}. {p['name']} - {p['count']} {p['unit']}\n"
                        
                        summary += f"\nTasdiqlaysizmi?"
                        
                        await message.answer(msg)
                        await NewShipment.confirm.set()
                        confirm_kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
                        confirm_kb.row("✅ Ha", "❌ Yo'q")
                        await message.answer(summary, reply_markup=confirm_kb)
        else:
             await status_msg.edit_text("⚠️ Ovozni tushunib bo'lmadi.")
    else:
        await status_msg.edit_text("⚠️ Server xatoligi: Kutubxonalar o'rnatilmagan (soundfile/ffmpeg).")

def register_handlers(dp: Dispatcher):
    dp.register_message_handler(handle_voice_message, content_types=types.ContentType.VOICE, state="*")
