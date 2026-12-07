from utils import data_manager
import os

def test_data_manager():
    print("Testing Data Manager...")
    
    # Test 1: Create Company
    company_name = "TestCompany_A"
    print(f"Creating company: {company_name}")
    if data_manager.create_company(company_name):
        print("Success: Company created.")
    else:
        print("Note: Company might already exist.")
        
    assert os.path.exists(os.path.join(data_manager.DATA_DIR, company_name, 'transactions.xlsx'))
    print(" Verified: Folder and file exist.")

    # Test 2: Add Product
    prod_name = "TestProduct_1"
    price = 15000
    print(f"Adding product: {prod_name}")
    data_manager.add_product(prod_name, price)
    products = data_manager.get_products()
    assert products[prod_name] == price
    print(" Verified: Product saved.")

    # Test 3: Record Transaction
    print("Recording transaction...")
    initial_in, initial_out, initial_bal = data_manager.get_balance(company_name)
    
    data_manager.add_transaction(company_name, "Yuk", prod_name, 10, price, 10*price)
    
    new_in, new_out, new_bal = data_manager.get_balance(company_name)
    print(f" Old Balance: {initial_bal}, New Balance: {new_bal}")
    
    assert new_bal == initial_bal + (10*price)
    print(" Verified: Balance updated correctly.")

    print("ALL TESTS PASSED")

if __name__ == "__main__":
    test_data_manager()
