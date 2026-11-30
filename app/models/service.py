from datetime import datetime, timezone
from app.extensions import db

ALLOWED_SERVICE_TYPES = {
    "paid_ad_campaign", "creator_placement", "content_distribution",
    "marketing_consultation", "account_audit", "content_production",
}

class Service(db.Model):
    __tablename__ = "services"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey("service_categories.id"), nullable=False, index=True)
    provider_id = db.Column(db.Integer, db.ForeignKey("providers.id"), nullable=True)
    service_type = db.Column(db.String(40), nullable=False)
    unit_label = db.Column(db.String(40), nullable=False, default="campaign")
    min_quantity = db.Column(db.Integer, nullable=False, default=1)
    max_quantity = db.Column(db.Integer, nullable=False, default=1)
    price_per_unit_kobo = db.Column(db.BigInteger, nullable=False)
    delivery_mode = db.Column(db.String(20), nullable=False, default="manual")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    category = db.relationship("Category")
    provider = db.relationship("Provider")

    def validate(self):
        if self.service_type not in ALLOWED_SERVICE_TYPES:
            raise ValueError("Unsupported service type.")
        if self.min_quantity < 1 or self.max_quantity < self.min_quantity:
            raise ValueError("Invalid service quantity limits.")
        if self.price_per_unit_kobo < 0:
            raise ValueError("Price cannot be negative.")
        if self.delivery_mode not in {"manual", "provider"}:
            raise ValueError("Delivery mode must be manual or provider.")
        if self.delivery_mode == "provider" and not self.provider_id:
            raise ValueError("Provider delivery requires a configured provider.")
