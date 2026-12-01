import secrets
from datetime import datetime, timezone
from app.extensions import db


def new_order_reference():
    return "BH" + secrets.token_hex(5).upper()


class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(20), unique=True, nullable=False, index=True, default=new_order_reference)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    service_id = db.Column(db.Integer, db.ForeignKey("services.id"), nullable=False)
    target_url = db.Column(db.String(2048), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price_kobo = db.Column(db.BigInteger, nullable=False)
    total_kobo = db.Column(db.BigInteger, nullable=False)
    status = db.Column(db.String(24), nullable=False, default="pending", index=True)
    provider_order_id = db.Column(db.String(120))
    status_note = db.Column(db.String(500))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    user = db.relationship("User")
    service = db.relationship("Service")
