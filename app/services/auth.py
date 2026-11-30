import os

def admin_ids():
    raw = os.getenv('ADMIN_TELEGRAM_IDS', '')
    return {int(value.strip()) for value in raw.split(',') if value.strip().isdigit()}

def is_admin_id(telegram_id):
    return int(telegram_id) in admin_ids()
