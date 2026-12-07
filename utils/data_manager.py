import os
import json
import openpyxl
import asyncio
from concurrent.futures import ThreadPoolExecutor
import zipfile
from openpyxl import Workbook, load_workbook
from datetime import datetime
import logging

# NOTE: logging is configured in bot.py — do not reconfigure here
logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

def _safe_load_workbook(path, data_only=False):
    try:
        return load_workbook(path, data_only=data_only)
    except (zipfile.BadZipFile, OSError, ValueError, IndexError) as e:
        logger.warning(f"Failed to load workbook {path}: {e}")
        return None

executor = ThreadPoolExecutor(max_workers=1) # Serial execution to prevent file corruption

def ensure_user_dir(user_id):
    path = os.path.join(DATA_DIR, str(user_id))
    if not os.path.exists(path):
        os.makedirs(path)
    prod_path = os.path.join(path, 'products.json')
    if not os.path.exists(prod_path):
        with open(prod_path, 'w') as f:
            json.dump({}, f)
    return path

def _get_companies_sync(user_id):
    path = ensure_user_dir(user_id)
    return [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)) and not d.startswith('.')]

# --- Async Helper ---
async def run_in_thread(func, *args):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, func, *args)

# --- Synchronous Internal Logic (Wrapped by Async) ---
def _create_company_sync(user_id, name, telegram_id, phone):
    user_path = ensure_user_dir(user_id)
    company_path = os.path.join(user_path, name)
    if not os.path.exists(company_path):
        os.makedirs(company_path)
        wb = Workbook()
        ws = wb.active
        ws.title = "Transactions"
        ws.append(["Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
        wb.save(os.path.join(company_path, 'transactions.xlsx'))
        
        config = {"telegram_id": telegram_id, "phone": phone}
        with open(os.path.join(company_path, 'config.json'), 'w') as f:
            json.dump(config, f)
        return True
    return False

def _update_company_config_sync(user_id, company, key, value):
    # Robust update
    user_path = ensure_user_dir(user_id) # Ensure dir exists
    company_path = os.path.join(user_path, company)
    if not os.path.exists(company_path): return False
    
    config_path = os.path.join(company_path, 'config.json')
    config = {}
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
        except Exception as e:
            logger.error(f"Error loading config for {company}: {e}")
        
    config[key] = value
    with open(config_path, 'w') as f:
        json.dump(config, f)
    return True

def _rename_company_sync(user_id, old_name, new_name):
    user_path = ensure_user_dir(user_id)
    old_path = os.path.join(user_path, old_name)
    new_path = os.path.join(user_path, new_name)
    
    if os.path.exists(old_path) and not os.path.exists(new_path):
        os.rename(old_path, new_path)
        return True
    return False

def _delete_company_soft_sync(user_id, company):
    user_path = ensure_user_dir(user_id)
    src = os.path.join(user_path, company)
    
    # Create .deleted folder
    deleted_dir = os.path.join(user_path, '.deleted')
    if not os.path.exists(deleted_dir):
        os.makedirs(deleted_dir)
        
    dst = os.path.join(deleted_dir, company)
    if os.path.exists(src):
        # If already in trash, overwrite
        if os.path.exists(dst):
            import shutil
            shutil.rmtree(dst)
        os.rename(src, dst)
        return True
    return False

def _restore_company_sync(user_id, company):
    user_path = ensure_user_dir(user_id)
    deleted_dir = os.path.join(user_path, '.deleted')
    src = os.path.join(deleted_dir, company)
    dst = os.path.join(user_path, company)
    
    if os.path.exists(src) and not os.path.exists(dst):
        os.rename(src, dst)
        return True
    return False

def _get_deleted_companies_sync(user_id):
    deleted_dir = os.path.join(DATA_DIR, str(user_id), '.deleted')
    if os.path.exists(deleted_dir):
        return [d for d in os.listdir(deleted_dir) if os.path.isdir(os.path.join(deleted_dir, d))]
    return []

def _delete_company_completely_sync(user_id, company):
    import shutil
    user_path = ensure_user_dir(user_id)
    target = os.path.join(user_path, company)
    
    if os.path.exists(target):
        try:
            shutil.rmtree(target)
            return True
        except Exception as e:
            logger.error(f"Error deleting company {company}: {e}")
            return False
    return False

# ... (add transaction and other methods) ...

# --- Public Async Methods ---

async def create_company(user_id, name, telegram_id=None, phone=None):
    return await run_in_thread(_create_company_sync, user_id, name, telegram_id, phone)

async def update_company_config(user_id, company, key, value):
    return await run_in_thread(_update_company_config_sync, user_id, company, key, value)

async def rename_company(user_id, old_name, new_name):
    return await run_in_thread(_rename_company_sync, user_id, old_name, new_name)

async def delete_company(user_id, company):
    return await run_in_thread(_delete_company_soft_sync, user_id, company)

async def restore_company(user_id, company):
    return await run_in_thread(_restore_company_sync, user_id, company)

async def get_deleted_companies(user_id):
    return await run_in_thread(_get_deleted_companies_sync, user_id)

# ... (add transaction wrapper) ...

def get_company_config(user_id, name):
    config_path = os.path.join(DATA_DIR, str(user_id), name, 'config.json')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading config for {name}: {e}")
            return {}
    return {}


# --- Drivers ---
def add_driver(user_id, name, telegram_id, phone=None):
    path = ensure_user_dir(user_id)
    drivers_file = os.path.join(path, 'drivers.json')
    if os.path.exists(drivers_file):
        with open(drivers_file, 'r') as f:
            drivers = json.load(f)
    else:
        drivers = {}
        
    drivers[str(telegram_id)] = {"name": name, "phone": phone}
    
    with open(drivers_file, 'w') as f:
        json.dump(drivers, f, indent=4)

def get_drivers(user_id):
    path = ensure_user_dir(user_id)
    drivers_file = os.path.join(path, 'drivers.json')
    if os.path.exists(drivers_file):
        with open(drivers_file, 'r') as f:
            return json.load(f)
    return {}

def delete_driver(user_id, telegram_id):
    path = ensure_user_dir(user_id)
    drivers_file = os.path.join(path, 'drivers.json')
    if os.path.exists(drivers_file):
        with open(drivers_file, 'r') as f:
            drivers = json.load(f)
        
        if str(telegram_id) in drivers:
            del drivers[str(telegram_id)]
            with open(drivers_file, 'w') as f:
                json.dump(drivers, f, indent=4)
            return True
    return False

# --- Deliveries ---
def create_delivery(user_id, shipment_id, driver_id, details):
    path = ensure_user_dir(user_id)
    deliveries_file = os.path.join(path, 'deliveries.json')
    if os.path.exists(deliveries_file):
        with open(deliveries_file, 'r') as f:
            deliveries = json.load(f)
    else:
        deliveries = {}
    
    deliveries[str(shipment_id)] = {
        "driver_id": driver_id,
        "details": details,
        "status": "new", # new, picked, delivered
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    with open(deliveries_file, 'w') as f:
        json.dump(deliveries, f, indent=4)

def update_delivery_status(user_id, shipment_id, status):
    path = ensure_user_dir(user_id)
    deliveries_file = os.path.join(path, 'deliveries.json')
    if os.path.exists(deliveries_file):
        with open(deliveries_file, 'r') as f:
            deliveries = json.load(f)
        
        if str(shipment_id) in deliveries:
            deliveries[str(shipment_id)]["status"] = status
            deliveries[str(shipment_id)]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            with open(deliveries_file, 'w') as f:
                json.dump(deliveries, f, indent=4)
            return deliveries[str(shipment_id)]
    return None

def get_delivery(user_id, shipment_id):
    path = ensure_user_dir(user_id)
    deliveries_file = os.path.join(path, 'deliveries.json')
    if os.path.exists(deliveries_file):
        with open(deliveries_file, 'r') as f:
            deliveries = json.load(f)
        return deliveries.get(str(shipment_id))
    return None

def _add_transaction_sync(user_id, company, transaction_type, product_name, count, price, total, comment, custom_date=None):
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    
    # Agar fayl yoki papka yo'q bo'lsa (Self-healing)
    company_path = os.path.join(DATA_DIR, str(user_id), company)
    if not os.path.exists(company_path):
        os.makedirs(company_path)
        logger.info(f"Recreated missing company directory for {company}")
        
        # Config faylini ham tiklash (default qiymatlar bilan)
        config = {"telegram_id": None, "phone": None}
        with open(os.path.join(company_path, 'config.json'), 'w') as f:
            json.dump(config, f)
            
    if not os.path.exists(file_path):
        wb = Workbook()
        ws = wb.active
        ws.title = "Transactions"
        ws.append(["Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
        wb.save(file_path)
        logger.info(f"Recreated missing transactions file for {company}")
    
    wb = _safe_load_workbook(file_path)
    
    # Agar fayl buzilgan bo'lsa (0 bayt yoki ochib bo'lmaydi)
    if not wb:
        logger.error(f"Corrupted file detected for {company}. Backing up and recreating.")
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            bak_path = f"{file_path}.{timestamp}.bak"
            os.rename(file_path, bak_path)
            logger.info(f"Backed up corrupted file to {bak_path}")
            
            # Yangi fayl yaratish
            wb = Workbook()
            ws = wb.active
            ws.title = "Transactions"
            ws.append(["Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
            wb.save(file_path)
            logger.info(f"Recreated fresh transactions file for {company}")
        except Exception as e:
            logger.error(f"Failed to recover corrupted file for {company}: {e}")
            return None
    try:
        ws = wb.active
        
        shipment_id = ""
        # Global counter logic should also be thread-safe or atomic.
        # We will assume single worker thread for now.
        if transaction_type == "Yuk":
            counter_file = os.path.join(DATA_DIR, 'counter.json')
            count_id = 1000
            if os.path.exists(counter_file):
                with open(counter_file, 'r') as f:
                    data = json.load(f)
                    count_id = data.get('last_id', 1000)
            new_count = count_id + 1
            with open(counter_file, 'w') as f:
                json.dump({'last_id': new_count}, f)
            shipment_id = new_count
    
        # Sana: custom_date berilsa uni ishlatamiz (restore uchun), aks holda hozirgi vaqt
        if custom_date:
            trx_date = str(custom_date).strip()
        else:
            trx_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        ws.append([
            trx_date,
            transaction_type,
            product_name,
            count,
            price,
            total,
            comment,
            shipment_id
        ])
        wb.save(file_path)
        return shipment_id, ws.max_row
    finally:
        wb.close()

def _get_balance_sync(user_id, company):
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return 0, 0, 0

    wb = _safe_load_workbook(file_path, data_only=True)
    if not wb: return 0, 0, 0
    try:
        ws = wb.active
        
        total_kirim = 0
        total_chiqim = 0
        
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or row[1] is None: continue
            t_type = row[1]
            try:
                # FIX: Robust number parsing
                val_str = str(row[5])
                val_clean = val_str.replace(" ", "").replace(",", "")
                total = float(val_clean)
            except (ValueError, TypeError, IndexError) as e:
                logger.warning(f"Skipping invalid row in balance calc: {row}, error: {e}")
                continue

            if t_type == "To'lov":
                total_kirim += total
            elif t_type == "Yuk":
                total_chiqim += total
            elif t_type == "Boshlang'ich":
                # Yangi tur: boshlang'ich qarz — chiqim (debitor) tomoni
                total_chiqim += total
                
        balance = total_chiqim - total_kirim
        return total_kirim, total_chiqim, balance
    finally:
        wb.close()

def _delete_last_transaction_sync(user_id, company):
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return False
    
    wb = _safe_load_workbook(file_path)
    if not wb: return False
    try:
        ws = wb.active
        max_row = ws.max_row
        if max_row > 1: # Don't delete header
            ws.delete_rows(max_row)
            wb.save(file_path)
            return True
        return False
    finally:
        wb.close()

def _get_transactions_sync(user_id, company, last_n=20):
    """Oxirgi N ta tranzaksiyani qaytaradi"""
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return []
    
    wb = _safe_load_workbook(file_path, data_only=True)
    if not wb: return []
    try:
        ws = wb.active
        
        rows = []
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
            vals = [cell.value for cell in row]
            if not vals or vals[0] is None: continue
            rows.append({
                'row_num': row_num,
                'date': str(vals[0]) if vals[0] else '',
                'type': vals[1] if len(vals) > 1 else '',
                'product': vals[2] if len(vals) > 2 else '',
                'count': vals[3] if len(vals) > 3 else 0,
                'price': vals[4] if len(vals) > 4 else 0,
                'total': vals[5] if len(vals) > 5 else 0,
                'comment': vals[6] if len(vals) > 6 else '',
                'id': vals[7] if len(vals) > 7 else ''
            })
        
        if last_n is None:
            return rows
        return rows[-last_n:]
    finally:
        wb.close()

def _edit_transaction_sync(user_id, company, row_num, field, value):
    """Tranzaksiyani tahrirlash. field: product, count, price, total"""
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return False
    
    wb = _safe_load_workbook(file_path)
    if not wb: return False
    try:
        ws = wb.active
        
        if row_num < 2 or row_num > ws.max_row:
            return False
        
        # Columns: Sana(1), Tur(2), Mahsulot(3), Soni(4), Narx(5), Jami(6), Izoh(7), ID(8)
        field_map = {
            'product': 3,
            'count': 4,
            'price': 5,
            'total': 6,
            'comment': 7
        }
        
        col = field_map.get(field)
        if not col:
            return False
        
        ws.cell(row=row_num, column=col, value=value)
        
        # Agar count yoki price o'zgartilsa — total avtomatik yangilansin
        if field in ('count', 'price'):
            count_val = ws.cell(row=row_num, column=4).value or 0
            price_val = ws.cell(row=row_num, column=5).value or 0
            try:
                new_total = float(str(count_val).replace(',', '')) * float(str(price_val).replace(',', ''))
                ws.cell(row=row_num, column=6, value=new_total)
            except:
                pass
        
        wb.save(file_path)
        return True
    finally:
        wb.close()

def _delete_transaction_by_row_sync(user_id, company, row_num):
    """Belgilangan qator bo'yicha tranzaksiyani o'chirish"""
    file_path = os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')
    if not os.path.exists(file_path):
        return False
    
    wb = _safe_load_workbook(file_path)
    if not wb: return False
    try:
        ws = wb.active
        
        if row_num < 2 or row_num > ws.max_row:
            return False
        
        ws.delete_rows(row_num)
        wb.save(file_path)
        return True
    finally:
        wb.close()

def _edit_product_sync(user_id, product_name, new_price=None, new_unit=None, new_name=None):
    """Mahsulotni tahrirlash"""
    path = ensure_user_dir(user_id)
    products_file = os.path.join(path, 'products.json')
    if not os.path.exists(products_file):
        return False
    
    with open(products_file, 'r') as f:
        products = json.load(f)
    
    if product_name not in products:
        return False
    
    prod = products[product_name]
    if isinstance(prod, (int, float)):
        prod = {"price": float(prod), "unit": "dona"}
    
    if new_price is not None:
        prod['price'] = float(new_price)
    if new_unit is not None:
        prod['unit'] = new_unit
    if new_name is not None and new_name != product_name:
        products[new_name] = prod
        del products[product_name]
    else:
        products[product_name] = prod
    
    with open(products_file, 'w') as f:
        json.dump(products, f, indent=4)
    return True

def _delete_product_sync(user_id, product_name):
    """Mahsulotni o'chirish"""
    path = ensure_user_dir(user_id)
    products_file = os.path.join(path, 'products.json')
    if not os.path.exists(products_file):
        return False
    
    with open(products_file, 'r') as f:
        products = json.load(f)
    
    if product_name not in products:
        return False
    
    del products[product_name]
    
    with open(products_file, 'w') as f:
        json.dump(products, f, indent=4)
    return True

# --- Public Async Methods ---

async def create_company(user_id, name, telegram_id=None, phone=None):
    return await run_in_thread(_create_company_sync, user_id, name, telegram_id, phone)

async def add_transaction(user_id, company, transaction_type, product_name, count, price, total, comment="", custom_date=None):
    return await run_in_thread(_add_transaction_sync, user_id, company, transaction_type, product_name, count, price, total, comment, custom_date)

async def get_balance(user_id, company):
    return await run_in_thread(_get_balance_sync, user_id, company)

async def delete_last_transaction(user_id, company):
    return await run_in_thread(_delete_last_transaction_sync, user_id, company)

async def get_transactions(user_id, company, last_n=20):
    return await run_in_thread(_get_transactions_sync, user_id, company, last_n)

async def edit_transaction(user_id, company, row_num, field, value):
    return await run_in_thread(_edit_transaction_sync, user_id, company, row_num, field, value)

async def delete_transaction_by_row(user_id, company, row_num):
    return await run_in_thread(_delete_transaction_by_row_sync, user_id, company, row_num)

async def edit_product(user_id, product_name, new_price=None, new_unit=None, new_name=None):
    return await run_in_thread(_edit_product_sync, user_id, product_name, new_price, new_unit, new_name)

async def delete_product(user_id, product_name):
    return await run_in_thread(_delete_product_sync, user_id, product_name)

async def reset_data(user_id):
    """Barcha ma'lumotlarni o'chirish (arxivlab) — async wrapper"""
    return await run_in_thread(_reset_data_sync, user_id)

def _get_daily_stats_sync(user_id):
    companies = _get_companies_sync(user_id)
    today_str = datetime.now().strftime("%Y-%m-%d")
    total_sales = 0
    total_payments = 0
    
    for comp in companies:
        xl_path = os.path.join(DATA_DIR, str(user_id), comp, 'transactions.xlsx')
        if not os.path.exists(xl_path): continue
        
        wb = _safe_load_workbook(xl_path, data_only=True)
        if not wb: continue
        try:
            if "Transactions" not in wb.sheetnames: continue
            ws = wb["Transactions"]
            
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]: continue
                # row: Sana, Tur, Mahsulot, Soni, Narxi, Jami, Izoh, ID
                try:
                    # Parse date from "2024-12-18 22:30" format
                    row_date_str = str(row[0]).split(" ")[0] # Get only date part
                    if row_date_str == today_str:
                        r_type = row[1]
                        r_prod = row[2] if len(row) > 2 else ''
                        r_total = float(str(row[5] or 0).replace(" ", "").replace(",", ""))
                        
                        # Boshlang'ich qarzni savdoga qo'shmaymiz
                        # (eski tur: Yuk+Boshlang'ich qarz, yangi tur: Boshlang'ich)
                        is_initial = (r_type == "Boshlang'ich" or
                                      (r_type == "Yuk" and r_prod == "Boshlang'ich qarz"))
                        if r_type == "Yuk" and not is_initial:
                            total_sales += r_total
                        elif r_type == "To'lov":
                            total_payments += r_total
                except Exception as e:
                    logger.error(f"Error processing row in daily stats: {e}")
                    continue
        finally:
            wb.close()
    return {"sales": total_sales, "payments": total_payments}

def _get_top_products_sync(user_id):
    companies = _get_companies_sync(user_id)
    prod_counts = {}
    
    for comp in companies:
        xl_path = os.path.join(DATA_DIR, str(user_id), comp, 'transactions.xlsx')
        if not os.path.exists(xl_path): continue
        wb = _safe_load_workbook(xl_path, data_only=True)
        if not wb: continue
        try:
            if "Transactions" not in wb.sheetnames: continue
            ws = wb["Transactions"]
            
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or len(row) < 5: continue
                r_type = row[1]
                r_prod = row[2]
                try:
                    r_count = float(str(row[3] or 0).replace(" ", "").replace(",", ""))
                    # Boshlang'ich qarzni mahsulot ro'yxatiga qo'shmaymiz
                    if r_type == "Yuk" and r_prod and r_prod != "Boshlang'ich qarz":
                        prod_counts[r_prod] = prod_counts.get(r_prod, 0) + r_count
                except Exception as e:
                    logger.error(f"Error processing row in daily stats: {e}")
                    continue
        finally:
            wb.close()

    # Sort
    sorted_prods = sorted(prod_counts.items(), key=lambda x: x[1], reverse=True)
    return sorted_prods[:5]

def _get_debtors_sync(user_id):
    companies = _get_companies_sync(user_id)
    debtors = []
    
    for comp in companies:
        _, _, balance = _get_balance_sync(user_id, comp)
        # Check for positive balance (Debt). Ignore negative (Advance payment).
        # Logic: add_transaction updates balance. If customer pays less, balance increases.
        if balance > 0:
             debtors.append((comp, balance))
    
    # Sort descending
    sorted_debtors = sorted(debtors, key=lambda x: x[1], reverse=True)
    return sorted_debtors

async def get_daily_stats(user_id): return await run_in_thread(_get_daily_stats_sync, user_id)
async def get_top_products(user_id): return await run_in_thread(_get_top_products_sync, user_id)
async def get_debtors(user_id): return await run_in_thread(_get_debtors_sync, user_id)

def _get_monthly_stats_sync(user_id, month_key=None):
    """Belgilangan oy uchun statistika. month_key='2026-01' formatda."""
    companies = _get_companies_sync(user_id)
    now = datetime.now()
    
    if month_key is None:
        month_prefix = now.strftime("%Y-%m")
        month_label = now.strftime("%B %Y")
    else:
        month_prefix = month_key
        # Oy nomini yaratish
        try:
            from datetime import datetime as dt_cls
            dt_obj = dt_cls.strptime(month_key + "-01", "%Y-%m-%d")
            month_label = dt_obj.strftime("%B %Y")
        except:
            month_label = month_key
    
    total_sales = 0
    total_payments = 0
    company_stats = []
    product_stats = {}
    
    for comp in companies:
        xl_path = os.path.join(DATA_DIR, str(user_id), comp, 'transactions.xlsx')
        if not os.path.exists(xl_path): continue
        wb = _safe_load_workbook(xl_path, data_only=True)
        if not wb: continue
        try:
            ws = wb.active
            
            comp_sales = 0
            comp_payments = 0
            
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]: continue
                try:
                    row_date = str(row[0]).split(" ")[0]
                    if not row_date.startswith(month_prefix): continue
                    
                    r_type = row[1]
                    r_total = float(str(row[5] or 0).replace(" ", "").replace(",", ""))
                    r_prod = row[2]
                    r_count = float(str(row[3] or 0).replace(" ", "").replace(",", ""))
                    
                    # Boshlang'ich qarzni savdo statistikasiga qo'shmaymiz
                    # (eski tur: Yuk+Boshlang'ich qarz, yangi tur: Boshlang'ich)
                    is_initial = (r_type == "Boshlang'ich" or
                                  (r_type == "Yuk" and r_prod == "Boshlang'ich qarz"))
                    if r_type == "Yuk" and not is_initial:
                        comp_sales += r_total
                        total_sales += r_total
                        if r_prod:
                            product_stats[r_prod] = product_stats.get(r_prod, 0) + r_count
                    elif r_type == "To'lov":
                        comp_payments += r_total
                        total_payments += r_total
                except:
                    continue
        finally:
            wb.close()
        
        if comp_sales > 0 or comp_payments > 0:
            _, _, balance = _get_balance_sync(user_id, comp)
            company_stats.append({
                'name': comp,
                'sales': comp_sales,
                'payments': comp_payments,
                'balance': balance
            })
    
    company_stats.sort(key=lambda x: x['sales'], reverse=True)
    top_products = sorted(product_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return {
        'month': now.strftime("%B %Y"),
        'total_sales': total_sales,
        'total_payments': total_payments,
        'companies': company_stats,
        'top_products': top_products
    }

def _get_overall_stats_sync(user_id):
    """Umumiy (barcha vaqt) statistika"""
    companies = _get_companies_sync(user_id)
    
    total_sales = 0
    total_payments = 0
    company_stats = []
    product_stats = {}
    
    for comp in companies:
        xl_path = os.path.join(DATA_DIR, str(user_id), comp, 'transactions.xlsx')
        if not os.path.exists(xl_path): continue
        wb = _safe_load_workbook(xl_path, data_only=True)
        if not wb: continue
        try:
            ws = wb.active
            
            comp_sales = 0
            comp_payments = 0
            
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]: continue
                try:
                    r_type = row[1]
                    r_total = float(str(row[5] or 0).replace(" ", "").replace(",", ""))
                    r_prod = row[2]
                    r_count = float(str(row[3] or 0).replace(" ", "").replace(",", ""))
                    
                    # Boshlang'ich qarzni savdo statistikasiga qo'shmaymiz
                    # (eski tur: Yuk+Boshlang'ich qarz, yangi tur: Boshlang'ich)
                    is_initial = (r_type == "Boshlang'ich" or
                                  (r_type == "Yuk" and r_prod == "Boshlang'ich qarz"))
                    if r_type == "Yuk" and not is_initial:
                        comp_sales += r_total
                        total_sales += r_total
                        if r_prod:
                            product_stats[r_prod] = product_stats.get(r_prod, 0) + r_count
                    elif r_type == "To'lov":
                        comp_payments += r_total
                        total_payments += r_total
                except:
                    continue
        finally:
            wb.close()
        
        _, _, balance = _get_balance_sync(user_id, comp)
        if comp_sales > 0 or comp_payments > 0 or balance != 0:
            company_stats.append({
                'name': comp,
                'sales': comp_sales,
                'payments': comp_payments,
                'balance': balance
            })
    
    company_stats.sort(key=lambda x: x['sales'], reverse=True)
    top_products = sorted(product_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return {
        'total_sales': total_sales,
        'total_payments': total_payments,
        'total_balance': total_sales - total_payments,
        'companies': company_stats,
        'top_products': top_products
    }

async def get_monthly_stats(user_id, month_key=None): return await run_in_thread(_get_monthly_stats_sync, user_id, month_key)
async def get_overall_stats(user_id): return await run_in_thread(_get_overall_stats_sync, user_id)

def _get_monthly_trends_sync(user_id, months=6):
    """Oxirgi N oy bo'yicha oyma-oy statistika"""
    from datetime import datetime
    from dateutil.relativedelta import relativedelta
    
    companies = _get_companies_sync(user_id)
    now = datetime.now()
    
    # Oxirgi N oy uchun dict
    monthly_data = {}
    for i in range(months - 1, -1, -1):
        dt = now - relativedelta(months=i)
        key = dt.strftime("%Y-%m")
        label = dt.strftime("%b %Y")
        monthly_data[key] = {'label': label, 'sales': 0, 'payments': 0}
    
    # Barcha firmalardan ma'lumot yig'ish
    for comp in companies:
        xl_path = os.path.join(DATA_DIR, str(user_id), comp, 'transactions.xlsx')
        if not os.path.exists(xl_path): continue
        wb = _safe_load_workbook(xl_path, data_only=True)
        if not wb: continue
        try:
            ws = wb.active
            
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]: continue
                try:
                    row_date = str(row[0]).split(" ")[0]
                    month_key = row_date[:7]  # "2026-02"
                    
                    if month_key not in monthly_data: continue
                    
                    r_type = row[1]
                    r_prod = row[2] if len(row) > 2 else ''
                    r_total = float(str(row[5] or 0).replace(" ", "").replace(",", ""))
                    
                    # Boshlang'ich qarzni savdo trendiga qo'shmaymiz
                    # (eski tur: Yuk+Boshlang'ich qarz, yangi tur: Boshlang'ich)
                    is_initial = (r_type == "Boshlang'ich" or
                                  (r_type == "Yuk" and r_prod == "Boshlang'ich qarz"))
                    if r_type == "Yuk" and not is_initial:
                        monthly_data[month_key]['sales'] += r_total
                    elif r_type == "To'lov":
                        monthly_data[month_key]['payments'] += r_total
                except:
                    continue
        finally:
            wb.close()
    
    # O'sish foizini hisoblash
    result = []
    prev_sales = 0
    for key in sorted(monthly_data.keys()):
        d = monthly_data[key]
        growth = 0
        if prev_sales > 0:
            growth = ((d['sales'] - prev_sales) / prev_sales) * 100
        prev_sales = d['sales']
        result.append({
            'month': d['label'],
            'sales': d['sales'],
            'payments': d['payments'],
            'growth': round(growth, 1)
        })
    
    return result

async def get_monthly_trends(user_id): return await run_in_thread(_get_monthly_trends_sync, user_id)

def get_excel_file(user_id, company):
    # Just return path, no need async
    return os.path.join(DATA_DIR, str(user_id), company, 'transactions.xlsx')

def get_company_id(user_id, name):
    # This is small JSON read, can stay sync or make async if needed. keeping sync for now as it's fast.
    config_path = os.path.join(DATA_DIR, str(user_id), name, 'config.json')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                return config.get("telegram_id")
        except Exception as e:
            logger.error(f"Error getting company ID for {name}: {e}")
            return None
    return None

def get_companies(user_id):
    path = ensure_user_dir(user_id)
    return [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)) and not d.startswith('.')]

def add_product(user_id, name, price, unit="dona"):
    path = ensure_user_dir(user_id)
    products_file = os.path.join(path, 'products.json')
    if os.path.exists(products_file):
        with open(products_file, 'r') as f:
            products = json.load(f)
    else:
        products = {}
        
    products[name] = {"price": float(price), "unit": unit}
    
    with open(products_file, 'w') as f:
        json.dump(products, f, indent=4)

def get_products(user_id):
    path = ensure_user_dir(user_id)
    products_file = os.path.join(path, 'products.json')
    if os.path.exists(products_file):
        with open(products_file, 'r') as f:
            data = json.load(f)
            # Backward compatibility normalization
            normalized = {}
            for k, v in data.items():
                if isinstance(v, (int, float)):
                    normalized[k] = {"price": float(v), "unit": "dona"}
                else:
                    normalized[k] = v
            return normalized
    return {}

def set_custom_price(user_id, company, product, price):
    # Update company config with custom price
    _update_company_config_sync(user_id, company, f"price_{product}", float(price))

def get_product_price(user_id, company, product):
    # 1. Check custom price
    config = get_company_config(user_id, company)
    custom_price = config.get(f"price_{product}")
    if custom_price is not None:
        return float(custom_price)
    
    # 2. Return default price
    products = get_products(user_id)
    prod_data = products.get(product)
    if prod_data:
        return prod_data['price']
    return 0.0

def _reset_data_sync(user_id):
    """Foydalanuvchi ma'lumotlarini to'liq tozalash.
    
    Windows file lock muammosidan qochish uchun:
    - Papkalarni ko'chirish/o'chirish o'rniga
    - Har bir transactions.xlsx ni faqat sarlavhagacha tushuramiz
    - config.json, products.json fayllarini tozalaymiz
    - Firma papkalarini o'chirishga harakat qilamiz
    """
    import shutil
    import gc
    
    user_path = os.path.join(DATA_DIR, str(user_id))
    if not os.path.exists(user_path):
        return True
    
    success_count = 0
    total_count = 0
    
    try:
        # 1. Har bir firma papkasini tozalash
        for firm_name in os.listdir(user_path):
            firm_path = os.path.join(user_path, firm_name)
            if not os.path.isdir(firm_path):
                # Firma bo'lmagan fayllarni ham o'chirish
                try:
                    os.remove(firm_path)
                except:
                    pass
                continue
            
            total_count += 1
            firm_cleared = True
            
            # transactions.xlsx — Sarlavhagacha tozalash (o'chirmasdan)
            tx_path = os.path.join(firm_path, 'transactions.xlsx')
            if os.path.exists(tx_path):
                try:
                    wb = Workbook()
                    ws = wb.active
                    ws.title = "Transactions"
                    ws.append(["Sana", "Tur", "Mahsulot", "Soni", "Narxi", "Jami", "Izoh", "ID"])
                    wb.save(tx_path)
                    wb.close()
                except Exception as e:
                    logger.error(f"transactions.xlsx tozalashda xato ({firm_name}): {e}")
                    firm_cleared = False
            
            # config.json — bo'sh qilish
            config_path = os.path.join(firm_path, 'config.json')
            try:
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump({"telegram_id": None, "phone": None}, f)
            except Exception as e:
                logger.error(f"config.json tozalashda xato ({firm_name}): {e}")
            
            # Firma papkasini o'chirishga urinish
            gc.collect()
            try:
                shutil.rmtree(firm_path, ignore_errors=True)
                if not os.path.exists(firm_path):
                    success_count += 1
                else:
                    # Papka o'chmadi (lock bor) — lekin ichidagi ma'lumotlar tozalangan
                    logger.warning(f"Firma papkasi o'chirilmadi (lock): {firm_name}, lekin tozalangan")
                    if firm_cleared:
                        success_count += 1  # Tozalangan deb hisoblaymiz
            except Exception as e:
                logger.error(f"Firma papkasini o'chirishda xato ({firm_name}): {e}")
                if firm_cleared:
                    success_count += 1
        
        # 2. products.json o'chirish
        products_path = os.path.join(user_path, 'products.json')
        if os.path.exists(products_path):
            try:
                with open(products_path, 'w', encoding='utf-8') as f:
                    json.dump({}, f)
                os.remove(products_path)
            except:
                try:
                    with open(products_path, 'w', encoding='utf-8') as f:
                        json.dump({}, f)
                except:
                    pass
        
        # 3. audit_log.json tozalash
        audit_path = os.path.join(DATA_DIR, 'audit_log.json')
        if os.path.exists(audit_path):
            try:
                with open(audit_path, 'w', encoding='utf-8') as f:
                    json.dump([], f)
            except:
                pass
        
        # 4. counter.json reset
        counter_path = os.path.join(DATA_DIR, 'counter.json')
        if os.path.exists(counter_path):
            try:
                with open(counter_path, 'w') as f:
                    json.dump({'last_id': 1000}, f)
            except:
                pass
        
        logger.info(f"Reset data: {success_count}/{total_count} firma tozalandi (user_id={user_id})")
        ensure_user_dir(user_id)
        return True
        
    except Exception as e:
        logger.error(f"Reset data fatal xato: {e}")
        return False

async def reset_data(user_id):
    """Barcha ma'lumotlarni o'chirish (arxivlab) — async wrapper"""
    return await run_in_thread(_reset_data_sync, user_id)


# --- Pending Invoices (Kutilayotgan fakturalar) ---
PENDING_INVOICES_FILE = os.path.join(DATA_DIR, 'pending_invoices.json')

def save_pending_invoice(target_telegram_id, invoice_data):
    """Yuborilmagan fakturani saqlash (mijoz /start bosmagan)"""
    try:
        if os.path.exists(PENDING_INVOICES_FILE):
            with open(PENDING_INVOICES_FILE, 'r', encoding='utf-8') as f:
                pending = json.load(f)
        else:
            pending = {}
        
        key = str(target_telegram_id)
        if key not in pending:
            pending[key] = []
        
        pending[key].append(invoice_data)
        
        with open(PENDING_INVOICES_FILE, 'w', encoding='utf-8') as f:
            json.dump(pending, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Pending invoice saqlashda xatolik: {e}")
        return False

def get_pending_invoices(telegram_id):
    """Foydalanuvchi uchun kutilayotgan fakturalarni olish"""
    try:
        if os.path.exists(PENDING_INVOICES_FILE):
            with open(PENDING_INVOICES_FILE, 'r', encoding='utf-8') as f:
                pending = json.load(f)
            return pending.get(str(telegram_id), [])
    except Exception as e:
        logger.error(f"Pending invoices o'qishda xatolik: {e}")
    return []

def clear_pending_invoices(telegram_id):
    """Yuborilgan fakturalarni tozalash"""
    try:
        if os.path.exists(PENDING_INVOICES_FILE):
            with open(PENDING_INVOICES_FILE, 'r', encoding='utf-8') as f:
                pending = json.load(f)
            
            key = str(telegram_id)
            if key in pending:
                del pending[key]
                with open(PENDING_INVOICES_FILE, 'w', encoding='utf-8') as f:
                    json.dump(pending, f, indent=4, ensure_ascii=False)
                return True
    except Exception as e:
        logger.error(f"Pending invoices tozalashda xatolik: {e}")
    return False
