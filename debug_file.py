import os
import openpyxl
from utils.data_manager import DATA_DIR, _safe_load_workbook

# Target specific user and company from the error report
import sys
USER_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 0  # python debug_file.py <user_id> "<company>"
COMPANY = sys.argv[2] if len(sys.argv) > 2 else "TestCompany"

def check_file():
    path = os.path.join(DATA_DIR, str(USER_ID), COMPANY, 'transactions.xlsx')
    print(f"Checking: {path}")
    
    if not os.path.exists(path):
        print("File does NOT exist.")
        return
        
    print(f"File size: {os.path.getsize(path)} bytes")
    
    try:
        wb = openpyxl.load_workbook(path)
        print("openpyxl.load_workbook: SUCCESS")
        print(f"Sheet names: {wb.sheetnames}")
        wb.close()
    except Exception as e:
        print(f"openpyxl.load_workbook FAILED: {type(e).__name__}: {e}")

    # Check safe load
    wb_safe = _safe_load_workbook(path)
    if wb_safe:
        print("_safe_load_workbook: SUCCESS")
    else:
        print("_safe_load_workbook: FAILED (Returned None)")

if __name__ == "__main__":
    check_file()
