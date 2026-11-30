from datetime import datetime, timezone
from app.extensions import db

class WalletTransaction(db.Model):
    """Append-only ledger. Positive amounts credit; negative amounts debit. Values are kobo."""
    __tablename__ = "wallet_transactions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    amount_kobo = db.Column(db.BigInteger, nullable=False)
    transaction_type = db.Column(db.String(32), nullable=False)
    reference = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.String(500), nullable=False)
    created_by_telegram_id = db.Column(db.BigInteger)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    user = db.relationship("User")
