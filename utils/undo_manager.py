import time
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Foydalanuvchining oxirgi amalini saqlash uchun
# {user_id: {'type': 'transaction', 'data': {'id': '...', 'company': '...', 'amount': ...}}}
_last_actions: Dict[int, Dict[str, Any]] = {}

def set_last_action(user_id: int, action_type: str, data: Dict[str, Any]):
    """Oxirgi amalni saqlash"""
    _last_actions[user_id] = {
        'type': action_type,
        'data': data,
        'timestamp': time.time()  # FIX: logging.time.time() → time.time()
    }
    logger.info(f"Undo action saved for {user_id}: {action_type}")

def get_last_action(user_id: int) -> Optional[Dict[str, Any]]:
    """Oxirgi amalni olish"""
    return _last_actions.get(user_id)

def clear_last_action(user_id: int):
    """Oxirgi amalni o'chirish"""
    if user_id in _last_actions:
        del _last_actions[user_id]
