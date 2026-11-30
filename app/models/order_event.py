from datetime import datetime, timezone
from app.extensions import db

class OrderEvent(db.Model):
    __tablename__ = "order_events"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    previous_status = db.Column(db.String(24))
    new_status = db.Column(db.String(24), nullable=False)
    note = db.Column(db.String(500))
    actor_telegram_id = db.Column(db.BigInteger)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
