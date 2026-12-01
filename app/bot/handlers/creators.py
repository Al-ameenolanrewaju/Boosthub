from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import TelegramError

from app.models import User, CreatorProfile, CampaignTask, CampaignSubmission
from app.services.auth import is_admin_id
from app.services.creators import (
    apply_creator, verify_creator, create_campaign_task, assign_campaign_task,
    creator_respond, submit_campaign_proof, review_campaign_submission,
)


def _admin(update):
    return bool(update.effective_user and is_admin_id(update.effective_user.id))


def _parts(text, count, usage):
    parts = [part.strip() for part in text.split("|", count - 1)]
    if len(parts) != count or any(not part for part in parts):
        raise ValueError(f"Usage: {usage}")
    return parts


async def creator_apply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    usage = "/creator_apply NAME | PLATFORMS | NICHE | COUNTRY | AUDIENCE_SIZE"
    try:
        parts = _parts(" ".join(context.args), 5, usage)
        profile = apply_creator(update.effective_user.id, *parts)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(
        f"Creator application received.\nProfile: {profile.display_name}\n"
        f"Status: {profile.status}\nAn administrator must verify your profile before assignments become available."
    )


async def creator_profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    profile = CreatorProfile.query.join(User).filter(User.telegram_id == update.effective_user.id).first()
    if profile is None:
        await update.effective_message.reply_text(
            "No creator profile yet. Apply with /creator_apply NAME | PLATFORMS | NICHE | COUNTRY | AUDIENCE_SIZE"
        )
        return
    await update.effective_message.reply_text(
        f"Creator profile: {profile.display_name}\nPlatforms: {profile.platforms}\n"
        f"Niche: {profile.niche}\nCountry: {profile.country}\n"
        f"Audience: {profile.audience_size:,}\nVerification: {profile.status}"
    )


async def creator_tasks_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    profile = CreatorProfile.query.join(User).filter(User.telegram_id == update.effective_user.id).first()
    if profile is None or profile.status != "verified" or not profile.user.is_active:
        await update.effective_message.reply_text("A verified, active creator profile is required.")
        return
    tasks = CampaignTask.query.filter_by(creator_id=profile.id).order_by(
        CampaignTask.created_at.desc()
    ).limit(20).all()
    if not tasks:
        await update.effective_message.reply_text("No campaign tasks are currently assigned to you.")
        return
    lines = ["Your campaign tasks:"]
    for task in tasks:
        lines.append(
            f"\n#{task.id} · {task.title}\nStatus: {task.status}\n"
            f"Campaign URL: {task.order.target_url}\nInstructions: {task.instructions[:220]}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def creator_accept_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _creator_respond(update, context, True)


async def creator_decline_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _creator_respond(update, context, False)


async def _creator_respond(update, context, accept):
    if len(context.args) != 1 or not context.args[0].isdigit():
        await update.effective_message.reply_text(
            "Usage: /creator_accept TASK_ID" if accept else "Usage: /creator_decline TASK_ID"
        )
        return
    try:
        task = creator_respond(int(context.args[0]), update.effective_user.id, accept)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(
        f"Task #{task.id} " + (
            "accepted. Use /creator_submit TASK_ID PROOF_URL | NOTES when complete."
            if accept else "declined and returned to the open pool."
        )
    )


async def creator_submit_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(context.args)
    try:
        parts = raw.split("|", 1)
        left = parts[0].strip().split(maxsplit=1)
        if len(left) != 2 or not left[0].isdigit():
            raise ValueError("Usage: /creator_submit TASK_ID PROOF_URL | NOTES")
        notes = parts[1].strip() if len(parts) > 1 else ""
        submission = submit_campaign_proof(int(left[0]), update.effective_user.id, left[1], notes)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(
        f"Proof submitted for task #{submission.task_id}. It is now awaiting administrator review."
    )


async def admin_creators_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    rows = CreatorProfile.query.order_by(CreatorProfile.created_at.desc()).limit(30).all()
    if not rows:
        await update.effective_message.reply_text("No creator applications yet.")
        return
    lines = ["Creator applications:"]
    for profile in rows:
        lines.append(
            f"\n{profile.display_name} · {profile.status}\n"
            f"Telegram ID: {profile.user.telegram_id}\n{profile.platforms} · {profile.niche}\n"
            f"{profile.country} · audience {profile.audience_size:,}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def admin_creator_verify_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2 or not context.args[0].isdigit():
        await update.effective_message.reply_text("Usage: /admin_creator_verify TELEGRAM_ID approve|reject")
        return
    try:
        profile = verify_creator(int(context.args[0]), context.args[1].lower(), update.effective_user.id)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(f"{profile.display_name} is now {profile.status}.")


async def admin_campaign_create_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    usage = "/admin_campaign_create ORDER_REF | TITLE | INSTRUCTIONS"
    try:
        order_ref, title, instructions = _parts(" ".join(context.args), 3, usage)
        task = create_campaign_task(order_ref, title, instructions, update.effective_user.id)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(
        f"Campaign task #{task.id} created for order {task.order.reference}."
    )


async def admin_campaign_assign_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2 or not all(arg.isdigit() for arg in context.args):
        await update.effective_message.reply_text("Usage: /admin_campaign_assign TASK_ID CREATOR_TELEGRAM_ID")
        return
    try:
        task = assign_campaign_task(int(context.args[0]), int(context.args[1]), update.effective_user.id)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    try:
        await context.bot.send_message(
            chat_id=task.creator.user.telegram_id,
            text=(
                f"New BoostHub campaign invitation\nTask #{task.id}: {task.title}\n"
                f"Campaign URL: {task.order.target_url}\n"
                f"Instructions: {task.instructions[:2500]}\n\n"
                f"Accept with /creator_accept {task.id} or decline with /creator_decline {task.id}."
            ),
        )
        notice = "Creator notified."
    except TelegramError:
        notice = "The creator could not be notified in Telegram; ask them to open the bot."
    await update.effective_message.reply_text(
        f"Task #{task.id} invited creator {task.creator.display_name}. {notice}"
    )


async def admin_campaign_tasks_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    tasks = CampaignTask.query.order_by(CampaignTask.created_at.desc()).limit(30).all()
    if not tasks:
        await update.effective_message.reply_text("No campaign tasks yet.")
        return
    lines = ["Campaign fulfilment queue:"]
    for task in tasks:
        creator = task.creator.display_name if task.creator else "Unassigned"
        lines.append(
            f"\n#{task.id} · {task.title}\nOrder: {task.order.reference} · {task.status}\n"
            f"Creator: {creator}\nCampaign URL: {task.order.target_url}"
        )
        if task.status == "pending_review":
            submission = CampaignSubmission.query.filter_by(
                task_id=task.id, status="pending_review"
            ).order_by(CampaignSubmission.submitted_at.desc()).first()
            if submission:
                lines.append(f"PROOF: {submission.proof_url}\nNotes: {submission.notes or '—'}")
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def admin_campaign_review_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    raw = " ".join(context.args)
    parts = raw.split(maxsplit=2)
    if len(parts) < 2 or not parts[0].isdigit():
        await update.effective_message.reply_text("Usage: /admin_campaign_review TASK_ID approve|reject [NOTE]")
        return
    note = parts[2] if len(parts) > 2 else ""
    try:
        task, submission = review_campaign_submission(
            int(parts[0]), parts[1].lower(), note, update.effective_user.id
        )
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return
    await update.effective_message.reply_text(
        f"Task #{task.id} proof {submission.status}. Campaign task status: {task.status}."
    )
