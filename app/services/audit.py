import json

from app.extensions import db
from app.models import AdminAuditLog


def record_admin_action(admin_telegram_id, action, details=None):
    """Add an admin audit record to the current transaction."""
    payload = json.dumps(details or {}, ensure_ascii=False, sort_keys=True, default=str)
    entry = AdminAuditLog(
        admin_telegram_id=int(admin_telegram_id),
        action=str(action)[:120],
        details=payload[:10000],
    )
    db.session.add(entry)
    return entry
