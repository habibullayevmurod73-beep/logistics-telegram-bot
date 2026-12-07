from utils import auth
import os

def test_add_user():
    print("Testing add_user...")
    try:
        # Use a dummy ID for testing
        test_id = 999999
        auth.add_user(test_id)
        
        # Verify user was added
        users = auth.get_users()
        if str(test_id) in users and users[str(test_id)]['active']:
            print("SUCCESS: User added successfully.")
        else:
            print("FAILURE: User not found in database.")
            
    except RecursionError:
        print("FAILURE: RecursionError detected!")
    except Exception as e:
        print(f"FAILURE: Unexpected error: {e}")

if __name__ == "__main__":
    # Ensure data directory exists
    if not os.path.exists('data'):
        os.makedirs('data')
    test_add_user()
