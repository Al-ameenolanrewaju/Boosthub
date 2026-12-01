from datetime import datetime, timezone
from urllib.parse import urlparse

from app.extensions import db
from app.models import User, Order, CreatorProfile, CampaignTask, CampaignSubmission, CampaignTaskEvent
from app.services.audit import record_admin_action


def _event(task, actor_id, event_type, details=None):
    db.session.add(CampaignTaskEvent(
        task_id=task.id, actor_telegram_id=int(actor_id),
        event_type=event_type, details=(details or "")[:2000],
    ))


def apply_creator(telegram_id, display_name, platforms, niche, country, audience_size):
    user = User.query.filter_by(telegram_id=int(telegram_id)).first()
    if user is None or not user.is_active:
        raise ValueError("Register with /start and make sure your account is active first.")
    try:
        audience = int(audience_size)
    except (TypeError, ValueError):
        raise ValueError("Audience size must be a whole number.")
    if audience < 0:
        raise ValueError("Audience size cannot be negative.")
    values = [display_name.strip(), platforms.strip(), niche.strip(), country.strip()]
    if any(not value for value in values):
        raise ValueError("Name, platforms, niche and country are required.")
    profile = CreatorProfile.query.filter_by(user_id=user.id).first()
    if profile is None:
        profile = CreatorProfile(user_id=user.id)
        db.session.add(profile)
    changed = profile.id is not None and (
        profile.display_name != values[0][:120]
        or profile.platforms != values[1][:300]
        or profile.niche != values[2][:160]
        or profile.country != values[3][:80]
        or profile.audience_size != audience
    )
    profile.display_name = values[0][:120]
    profile.platforms = values[1][:300]
    profile.niche = values[2][:160]
    profile.country = values[3][:80]
    profile.audience_size = audience
    if profile.status != "verified" or changed:
        profile.status = "pending"
    db.session.commit()
    return profile


def verify_creator(telegram_id, decision, admin_id):
    profile = CreatorProfile.query.join(User).filter(User.telegram_id == int(telegram_id)).with_for_update().first()
    if profile is None:
        raise ValueError("Creator application not found.")
    if decision not in {"approve", "reject"}:
        raise ValueError("Choose approve or reject.")
    profile.status = "verified" if decision == "approve" else "rejected"
    record_admin_action(admin_id, "creator_application_reviewed", {
        "creator_telegram_id": int(telegram_id), "decision": decision,
    })
    db.session.commit()
    return profile


def create_campaign_task(order_reference, title, instructions, admin_id, due_at=None):
    order = Order.query.filter_by(reference=order_reference.upper()).first()
    if order is None:
        raise ValueError("Order not found.")
    if order.service.service_type not in {"creator_placement", "content_distribution"}:
        raise ValueError("Only creator-placement and content-distribution orders can become campaign tasks.")
    if order.status not in {"pending", "processing", "in_progress"}:
        raise ValueError("The order must be pending, processing or in progress.")
    if not title.strip() or not instructions.strip():
        raise ValueError("Campaign title and instructions are required.")
    task = CampaignTask(
        order_id=order.id, title=title.strip()[:180],
        instructions=instructions.strip()[:10000],
        created_by_telegram_id=int(admin_id), due_at=due_at,
    )
    db.session.add(task)
    db.session.flush()
    _event(task, admin_id, "task_created", f"Order {order.reference}")
    record_admin_action(admin_id, "campaign_task_created", {
        "task_id": task.id, "order_reference": order.reference,
    })
    db.session.commit()
    return task


def assign_campaign_task(task_id, creator_telegram_id, admin_id):
    task = CampaignTask.query.filter_by(id=int(task_id)).with_for_update().first()
    if task is None:
        raise ValueError("Campaign task not found.")
    if task.status != "open" or task.creator_id is not None:
        raise ValueError("Task is not open for assignment.")
    profile = CreatorProfile.query.join(User).filter(
        User.telegram_id == int(creator_telegram_id)
    ).with_for_update().first()
    if profile is None or profile.status != "verified" or not profile.user.is_active:
        raise ValueError("Creator must have a verified profile and an active account.")
    task.creator_id = profile.id
    task.status = "invited"
    task.assigned_at = datetime.now(timezone.utc)
    _event(task, admin_id, "creator_invited", f"Creator Telegram ID {creator_telegram_id}")
    record_admin_action(admin_id, "campaign_creator_assigned", {
        "task_id": task.id, "creator_telegram_id": int(creator_telegram_id),
    })
    db.session.commit()
    return task


def creator_respond(task_id, telegram_id, accept):
    task = CampaignTask.query.filter_by(id=int(task_id)).with_for_update().first()
    if task is None or task.creator is None or task.creator.user.telegram_id != int(telegram_id):
        raise ValueError("That task is not assigned to your account.")
    if task.creator.status != "verified" or not task.creator.user.is_active:
        raise ValueError("Your creator profile must remain verified and your account active.")
    if task.status != "invited":
        raise ValueError("This invitation is no longer awaiting a response.")
    if accept:
        task.status = "accepted"
        task.accepted_at = datetime.now(timezone.utc)
        event = "invitation_accepted"
    else:
        task.status = "open"
        task.creator_id = None
        task.assigned_at = None
        event = "invitation_declined"
    _event(task, telegram_id, event)
    db.session.commit()
    return task


def submit_campaign_proof(task_id, telegram_id, proof_url, notes=""):
    task = CampaignTask.query.filter_by(id=int(task_id)).with_for_update().first()
    if task is None or task.creator is None or task.creator.user.telegram_id != int(telegram_id):
        raise ValueError("That task is not assigned to your account.")
    if task.creator.status != "verified" or not task.creator.user.is_active:
        raise ValueError("Your creator profile must remain verified and your account active.")
    if task.status != "accepted":
        raise ValueError("Only accepted tasks can receive proof submissions.")
    parsed = urlparse(proof_url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("Proof must be a valid HTTP or HTTPS link.")
    submission = CampaignSubmission(
        task_id=task.id, proof_url=proof_url.strip()[:2048],
        notes=notes.strip()[:5000] or None, status="pending_review",
    )
    db.session.add(submission)
    task.status = "pending_review"
    _event(task, telegram_id, "proof_submitted", proof_url.strip()[:500])
    db.session.commit()
    return submission


def review_campaign_submission(task_id, decision, note, admin_id):
    task = CampaignTask.query.filter_by(id=int(task_id)).with_for_update().first()
    if task is None or task.status != "pending_review":
        raise ValueError("No campaign submission is awaiting review for that task.")
    submission = CampaignSubmission.query.filter_by(
        task_id=task.id, status="pending_review"
    ).order_by(CampaignSubmission.submitted_at.desc()).first()
    if submission is None:
        raise ValueError("Pending proof submission not found.")
    if decision not in {"approve", "reject"}:
        raise ValueError("Choose approve or reject.")
    submission.status = "approved" if decision == "approve" else "rejected"
    submission.review_note = (note or "")[:1000] or None
    submission.reviewed_by_telegram_id = int(admin_id)
    submission.reviewed_at = datetime.now(timezone.utc)
    if decision == "approve":
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
    else:
        task.status = "accepted"
    _event(task, admin_id, "proof_approved" if decision == "approve" else "proof_rejected", note)
    record_admin_action(admin_id, "campaign_submission_reviewed", {
        "task_id": task.id, "submission_id": submission.id, "decision": decision,
    })
    db.session.commit()
    return task, submission
