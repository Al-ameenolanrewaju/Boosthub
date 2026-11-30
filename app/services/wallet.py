from sqlalchemy import func
from app.extensions import db
from app.models import WalletTransaction

def wallet_balance_kobo(user_id):
    value = db.session.query(func.coalesce(func.sum(WalletTransaction.amount_kobo), 0)).filter_by(user_id=user_id).scalar()
    return int(value or 0)

def add_ledger_entry(user_id, amount_kobo, transaction_type, reference, description, actor_telegram_id=None):
    if not amount_kobo:
        raise ValueError("A wallet transaction must have a non-zero amount.")
    entry = WalletTransaction(
        user_id=user_id, amount_kobo=int(amount_kobo), transaction_type=transaction_type,
        reference=reference, description=description[:500], created_by_telegram_id=actor_telegram_id,
    )
    db.session.add(entry)
    return entry

def format_naira(amount_kobo):
    return f"₦{amount_kobo / 100:,.2f}"
