from datetime import datetime, timezone
from app.extensions import db

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, unique=True, nullable=False, index=True)
    username = db.Column(db.String(64), nullable=True, index=True)
    first_name = db.Column(db.String(128), nullable=False, default='')
    last_name = db.Column(db.String(128), nullable=True)
    language_code = db.Column(db.String(16), nullable=True)
    is_bot = db.Column(db.Boolean, nullable=False, default=False)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    last_seen_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    def update_from_telegram(self, telegram_user, is_admin=False):
        self.username = telegram_user.username
        self.first_name = telegram_user.first_name or ''
        self.last_name = telegram_user.last_name
        self.language_code = telegram_user.language_code
        self.is_bot = telegram_user.is_bot
        self.is_admin = bool(is_admin)
        self.last_seen_at = datetime.now(timezone.utc)
