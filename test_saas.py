from utils import data_manager, auth
import os

def test_saas():
    print("Testing SaaS Features...")
    
    # Test User ID (Simulate)
    admin_id = 111111
    user_b_id = 999999
    
    # Auth Test
    print("1. Auth Test")
    auth.ensure_users_file()
    auth.add_user(admin_id, days=365)
    assert auth.check_access(admin_id) == True
    assert auth.check_access(user_b_id) == False
    print(" Auth passed.")

    # Data Isolation Test
    print("2. Data Isolation Test")
    company_name = "AdminCorp"
    data_manager.create_company(admin_id, company_name)
    
    # Admin sees it
    comps_a = data_manager.get_companies(admin_id)
    assert company_name in comps_a
    
    # User B sees nothing
    comps_b = data_manager.get_companies(user_b_id)
    assert company_name not in comps_b
    print(" Isolation passed.")

    # Receipt ID Test
    print("3. Receipt ID Test")
    data_manager.add_product(admin_id, "Cement", 500)
    
    # Transaction 1
    id1 = data_manager.add_transaction(admin_id, company_name, "Yuk", "Cement", 1, 500, 500)
    # Transaction 2
    id2 = data_manager.add_transaction(admin_id, company_name, "Yuk", "Cement", 1, 500, 500)
    
    print(f" IDs generated: {id1}, {id2}")
    assert id2 > id1
    print(" Receipt ID passed.")
    
    print("ALL SAAS TESTS PASSED")

if __name__ == "__main__":
    test_saas()
