import json
import os
import datetime
from config import OWNER_ID

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

def ensure_users_file():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w') as f:
            json.dump({}, f)

def get_users():
    ensure_users_file()
    try:
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    except: return {}

def save_users(users):
    ensure_users_file()
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)



def add_user(user_id, days=30, role="admin"):
    users = get_users()
    # Admin uchun cheksiz muddat (expiry yo'q), boshqalar uchun days kun
    if role == "admin":
        expiry_str = None
    else:
        expiry_str = (datetime.datetime.now() + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    
    # Preserve existing data if any
    if str(user_id) in users:
        users[str(user_id)]["active"] = True
        users[str(user_id)]["expiry"] = expiry_str
        users[str(user_id)]["role"] = role
        if "start_date" not in users[str(user_id)]:
             users[str(user_id)]["start_date"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    else:
        users[str(user_id)] = {
            "active": True,
            "role": role,
            "start_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "expiry": expiry_str
        }
    save_users(users)

def is_admin(user_id):
    if user_id == OWNER_ID: return True
    users = get_users()
    return users.get(str(user_id), {}).get("role") == "admin"

def update_user_info(user_id, username, full_name):
    users = get_users()
    uid = str(user_id)
    if uid not in users:
        # If user doesn't exist yet (e.g. requesting access), we create a provisional record
        # But usually we wait for approval.
        pass
    
    if uid in users:
        users[uid]["username"] = username
        users[uid]["full_name"] = full_name
        save_users(users)

def check_access(user_id, _visited=None):
    # Owner always has access
    if user_id == OWNER_ID:
        return True
    
    # Omborchi bo'lsa — egasining ruxsatini tekshirish
    # _visited: sonsiz rekursiyadan himoya (workers.json buzilgan bo'lsa)
    owner_id = get_owner_for_worker(user_id)
    if owner_id:
        if _visited is None:
            _visited = set()
        if owner_id in _visited:
            return False  # Rekursiv loop — ruxsat berilmaydi
        _visited.add(owner_id)
        return check_access(owner_id, _visited)
    
    users = get_users()
    user_data = users.get(str(user_id))
    
    if not user_data:
        return False
    
    if not user_data.get("active", False):
        return False
    
    # Admin uchun muddat tekshirilmaydi (cheksiz kirish)
    if user_data.get("role") == "admin":
        return True
        
    expiry_str = user_data.get("expiry")
    if expiry_str:
        try:
            expiry = datetime.datetime.strptime(expiry_str, "%Y-%m-%d %H:%M:%S")
            if datetime.datetime.now() > expiry:
                return False
        except (ValueError, TypeError):
            pass  # Noto'g'ri format — bloklamaymiz
            
    return True

def deactivate_user(user_id):
    users = get_users()
    uid = str(user_id)
    if uid in users:
        users[uid]["active"] = False
        save_users(users)
        return True
    return False

def activate_user(user_id, days=30):
    """Foydalanuvchi obunasini tiklash — mavjud rolni saqlab qoladi"""
    users = get_users()
    uid = str(user_id)
    # Mavjud rolni saqlaymiz (admin rolini o'chirmaymiz)
    existing_role = users.get(uid, {}).get("role", "user")
    return add_user(user_id, days, role=existing_role)

# --- Worker Management ---
WORKERS_FILE = os.path.join(DATA_DIR, 'workers.json')

def _load_workers():
    if not os.path.exists(WORKERS_FILE):
        with open(WORKERS_FILE, 'w') as f:
            json.dump({}, f)
    try:
        with open(WORKERS_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def _save_workers(data):
    with open(WORKERS_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def add_worker(owner_id, worker_id, name=""):
    """Bosh omborchi o'z omborchisini qo'shadi"""
    data = _load_workers()
    data[str(worker_id)] = {
        "owner_id": owner_id,
        "name": name,
        "added_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    _save_workers(data)
    return True

def remove_worker(worker_id):
    """Omborchini o'chirish"""
    data = _load_workers()
    if str(worker_id) in data:
        del data[str(worker_id)]
        _save_workers(data)
        return True
    return False

def get_workers(owner_id):
    """Bosh omborchining barcha omborchilari"""
    data = _load_workers()
    result = {}
    for wid, info in data.items():
        if info.get("owner_id") == owner_id:
            result[wid] = info
    return result

def get_owner_for_worker(worker_id):
    """Omborchi qaysi bosh omborchiga tegishli"""
    data = _load_workers()
    info = data.get(str(worker_id))
    if info:
        return info.get("owner_id")
    return None

def is_worker(user_id):
    """Bu foydalanuvchi omborchimi?"""
    data = _load_workers()
    return str(user_id) in data

def get_effective_user_id(user_id):
    """Omborchi bo'lsa ownerning ID sini qaytaradi, aks holda o'zini"""
    owner = get_owner_for_worker(user_id)
    return owner if owner else user_id

