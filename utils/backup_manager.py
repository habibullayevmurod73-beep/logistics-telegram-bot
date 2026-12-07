"""
Avtomatik backup tizimi — har kuni data papkasini nusxalaydi.
"""
import os
import shutil
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
BACKUP_DIR = os.path.join(os.path.dirname(__file__), '..', 'backups')


def create_backup():
    """Data papkasini nusxalash"""
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
    
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M')
    backup_name = f"backup_{timestamp}"
    backup_path = os.path.join(BACKUP_DIR, backup_name)
    
    try:
        shutil.copytree(DATA_DIR, backup_path)
        logger.info(f"Backup yaratildi: {backup_name}")
        
        # Eski backuplarni tozalash (7 kundan eski)
        cleanup_old_backups(keep_days=7)
        
        return backup_name
    except Exception as e:
        logger.error(f"Backup xatosi: {e}")
        return None


def cleanup_old_backups(keep_days=7):
    """Eski backuplarni o'chirish"""
    if not os.path.exists(BACKUP_DIR):
        return
    
    now = datetime.now()
    for name in os.listdir(BACKUP_DIR):
        path = os.path.join(BACKUP_DIR, name)
        if not os.path.isdir(path):
            continue
        
        # Yaratilgan vaqtni tekshirish
        try:
            # backup_2026-02-12_10-00 formatida
            date_str = name.replace('backup_', '').split('_')[0]
            backup_date = datetime.strptime(date_str, '%Y-%m-%d')
            if (now - backup_date).days > keep_days:
                shutil.rmtree(path)
                logger.info(f"Eski backup o'chirildi: {name}")
        except:
            pass


def get_backup_list():
    """Mavjud backuplar ro'yxati"""
    if not os.path.exists(BACKUP_DIR):
        return []
    
    backups = []
    for name in sorted(os.listdir(BACKUP_DIR), reverse=True):
        path = os.path.join(BACKUP_DIR, name)
        if os.path.isdir(path):
            size = sum(
                os.path.getsize(os.path.join(dp, f))
                for dp, _, files in os.walk(path)
                for f in files
            )
            backups.append({
                'name': name,
                'size_mb': round(size / (1024 * 1024), 2),
                'date': name.replace('backup_', '').replace('_', ' ')
            })
    return backups


async def backup_scheduler(bot, owner_id, hour=15, minute=30):
    """Har kuni belgilangan vaqtda avtomatik backup"""
    from datetime import timedelta
    while True:
        now = datetime.now()
        # Keyingi backup vaqtini hisoblash
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if now >= target:
            target = target + timedelta(days=1)  # FIX: day+1 oy oxirida xato beradi
        
        wait_seconds = (target - now).total_seconds()
        await asyncio.sleep(wait_seconds)
        
        try:
            backup_name = create_backup()
            if backup_name:
                try:
                    await bot.send_message(
                        owner_id,
                        f"💾 <b>Avtomatik backup</b>\n\n"
                        f"✅ Backup yaratildi: {backup_name}\n"
                        f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                        parse_mode="HTML"
                    )
                except:
                    pass
        except Exception as e:
            logger.error(f"Backup scheduler xatosi: {e}")
