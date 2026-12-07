from utils import data_manager
import os
import json
from datetime import datetime

def test_stats():
    user_id = 999
    # Create temp dir
    path = data_manager.ensure_user_dir(user_id)
    
    # Add dummy transactions manually to test indexing
    import openpyxl
    comp_name = "TestComp"
    data_manager._create_company_sync(user_id, comp_name, None, "123")
    
    xl_path = os.path.join(path, comp_name, 'transactions.xlsx')
    wb = openpyxl.load_workbook(xl_path)
    ws = wb.active
    
    # Header: Sana, Tur, Mahsulot, Soni, Narxi, Jami, Izoh, ID
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    ws.append([today, "Yuk", "Cement", 10, 50000, 500000, "Test", 1001])
    ws.append([today, "To'lov", "To'lov", 1, 300000, 300000, "Test", ""])
    wb.save(xl_path)
    
    # Test stats
    stats = data_manager._get_daily_stats_sync(user_id)
    print(f"Stats: {stats}")
    assert stats['sales'] == 500000
    assert stats['payments'] == 300000
    
    # Test top products
    top = data_manager._get_top_products_sync(user_id)
    print(f"Top: {top}")
    assert top[0][0] == "Cement"
    assert top[0][1] == 10
    
    print("VERIFICATION SUCCESSFUL")

if __name__ == "__main__":
    test_stats()
