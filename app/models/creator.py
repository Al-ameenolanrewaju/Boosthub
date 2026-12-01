from datetime import datetime, timezone
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class CreatorProfile(db.Model):
    __tablename__ = "creator_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True, index=True)
    display_name = db.Column(db.String(120), nullable=False)
    platforms = db.Column(db.String(300), nullable=False)
    niche = db.Column(db.String(160), nullable=False)
    country = db.Column(db.String(80), nullable=False)
    audience_size = db.Column(db.BigInteger, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    user = db.relationship("User")


class CampaignTask(db.Model):
    __tablename__ = "campaign_tasks"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    creator_id = db.Column(db.Integer, db.ForeignKey("creator_profiles.id"), nullable=True, index=True)
    title = db.Column(db.String(180), nullable=False)
    instructions = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(24), nullable=False, default="open", index=True)
    due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_by_telegram_id = db.Column(db.BigInteger, nullable=False)
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=True)
    accepted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    order = db.relationship("Order")
    creator = db.relationship("CreatorProfile")


class CampaignSubmission(db.Model):
    __tablename__ = "campaign_submissions"
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("campaign_tasks.id"), nullable=False, index=True)
    proof_url = db.Column(db.String(2048), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending_review", index=True)
    review_note = db.Column(db.String(1000), nullable=True)
    reviewed_by_telegram_id = db.Column(db.BigInteger, nullable=True)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    task = db.relationship("CampaignTask")


class CampaignTaskEvent(db.Model):
    __tablename__ = "campaign_task_events"
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("campaign_tasks.id"), nullable=False, index=True)
    actor_telegram_id = db.Column(db.BigInteger, nullable=False)
    event_type = db.Column(db.String(60), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    task = db.relationship("CampaignTask")
