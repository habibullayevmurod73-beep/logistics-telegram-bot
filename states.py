from aiogram.dispatcher.filters.state import State, StatesGroup

class AddCompany(StatesGroup):
    name = State()
    phone = State() # NEW
    telegram_id = State()

class AddProduct(StatesGroup):
    name = State()
    price = State()
    unit = State()

class NewShipment(StatesGroup):
    select_company = State()
    select_product = State()
    enter_price = State()
    select_unit = State()    # kg yoki dona tanlash
    enter_count = State()
    add_more = State()
    confirm = State()

class NewPayment(StatesGroup):
    select_company = State()
    enter_amount = State()

class AddDriver(StatesGroup):
    name = State()
    phone = State() # ID will be taken from user input or contact
    enter_amount = State()

class Settings(StatesGroup):
    main_menu = State()
    select_company = State()
    company_action = State() # Rename, Edit Phone, Delete
    edit_value = State() # The new value

class EnterDebt(StatesGroup):
    select_company = State()
    enter_amount = State()

class AddWorker(StatesGroup):
    enter_id = State()

class SearchCompany(StatesGroup):
    waiting_query = State()

class ExcelExport(StatesGroup):
    select_company = State()

class DebtLimit(StatesGroup):
    select_company = State()
    enter_limit = State()

class AktSverka(StatesGroup):
    select_company = State()     # Firma tanlash
    select_period = State()      # Davr tanlash (bu oy / o'tgan oy / boshqa / hammasi)
    enter_date_from = State()    # Boshlanish sanasi (DD.MM.YYYY)
    enter_date_to = State()      # Tugash sanasi (DD.MM.YYYY)
