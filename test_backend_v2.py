from utils import data_manager
import os

def test_data_manager_v2():
    print("Testing Data Manager V2...")
    
    # Test 1: Create Company with ID
    company_name = "TestClient_WithID"
    tg_id = 123456789
    print(f"Creating company: {company_name} with ID {tg_id}")
    data_manager.create_company(company_name, telegram_id=tg_id)
        
    saved_id = data_manager.get_company_id(company_name)
    print(f"Saved ID: {saved_id}")
    assert saved_id == tg_id
    print(" Verified: ID saved and retrieved.")

    print("ALL NEW TESTS PASSED")

if __name__ == "__main__":
    test_data_manager_v2()
