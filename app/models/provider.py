from app.extensions import db

class Provider(db.Model):
    """Provider credentials are referenced by environment-variable name, never stored here."""
    __tablename__ = "providers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    adapter_type = db.Column(db.String(40), nullable=False, default="generic_json")
    endpoint_url = db.Column(db.String(500), nullable=False)
    api_key_env = db.Column(db.String(100), nullable=False)
    is_enabled = db.Column(db.Boolean, nullable=False, default=False)
    timeout_seconds = db.Column(db.Integer, nullable=False, default=20)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)
