import logging
# Configure dummy logging to avoid output spam during verification
logging.basicConfig(level=logging.CRITICAL)

try:
    print("Importing handlers...")
    from handlers import admin, shipment, payment, settings, reports, smart
    print("Imports successful.")
except Exception as e:
    print(f"Import Error: {e}")
    exit(1)

try:
    print("Initializing Bot and Dispatcher...")
    from aiogram import Bot, Dispatcher
    from aiogram.contrib.fsm_storage.memory import MemoryStorage
    from config import API_TOKEN

    bot = Bot(token=API_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(bot, storage=storage)
    print("Bot initialized.")
except Exception as e:
    print(f"Bot Init Error: {e}")
    exit(1)

try:
    print("Registering handlers...")
    admin.register_handlers(dp)
    print("Admin registered.")
    
    settings.register_handlers(dp)
    print("Settings registered.")
    
    shipment.register_handlers(dp)
    print("Shipment registered.")
    
    payment.register_handlers(dp)
    print("Payment registered.")
    
    reports.register_handlers(dp)
    print("Reports registered.")
    
    smart.register_handlers(dp)
    print("Smart registered.")
    
    print("All handlers registered successfully!")
except Exception as e:
    print(f"Registration Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
