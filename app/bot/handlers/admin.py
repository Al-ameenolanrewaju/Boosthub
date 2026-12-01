import re
import secrets

from telegram import Update
from telegram.ext import ContextTypes

from app.extensions import db
from app.models import User, Category, Service
from app.models.service import ALLOWED_SERVICE_TYPES
from app.services.auth import is_admin_id
from app.services.audit import record_admin_action
from app.services.wallet import add_ledger_entry, wallet_balance_kobo, format_naira
from app.services.orders import update_order_status


def _require_admin(update):
    return bool(update.effective_user and is_admin_id(update.effective_user.id))


async def admin_services_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _require_admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    rows = Service.query.order_by(Service.code).all()
    if not rows:
        await update.effective_message.reply_text("No services yet. Add one with /admin_service_add.")
        return
    lines = ["Admin service catalogue:"]
    for item in rows:
        lines.append(
            f"{item.code} | {item.name} | {format_naira(item.price_per_unit_kobo)} | "
            f"{'active' if item.is_active else 'disabled'}"
        )
    await update.effective_message.reply_text("\n".join(lines))


async def admin_add_service_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _require_admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    raw = update.effective_message.text.partition(" ")[2]
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) != 9:
        await update.effective_message.reply_text(
            "Format:\n/admin_service_add CODE | NAME | CATEGORY | TYPE | UNIT | MIN | MAX | PRICE_KOBO | DESCRIPTION\n"
            "Allowed TYPE values: " + ", ".join(sorted(ALLOWED_SERVICE_TYPES))
        )
        return
    code, name, category_name, service_type, unit, min_raw, max_raw, price_raw, description = parts
    code = code.upper()
    if not re.fullmatch(r"[A-Z0-9_-]{2,40}", code):
        await update.effective_message.reply_text("CODE must contain 2–40 letters, numbers, _ or -.")
        return
    if service_type not in ALLOWED_SERVICE_TYPES:
        await update.effective_message.reply_text("That service type is not allowed.")
        return
    try:
        minimum, maximum, price = int(min_raw), int(max_raw), int(price_raw)
        if minimum < 1 or maximum < minimum or price < 1:
            raise ValueError("Minimum, maximum or price is invalid.")
        slug = re.sub(r"[^a-z0-9]+", "-", category_name.lower()).strip("-")[:64]
        if not slug:
            raise ValueError("Category name is required.")
        if Service.query.filter_by(code=code).first():
            raise ValueError(f"Service code {code} already exists.")
        category = Category.query.filter_by(slug=slug).first()
        if category is None:
            category = Category(slug=slug, name=category_name[:100])
            db.session.add(category)
            db.session.flush()
        service = Service(
            code=code, name=name[:160], description=description, category_id=category.id,
            service_type=service_type, unit_label=unit[:40] or "campaign",
            min_quantity=minimum, max_quantity=maximum, price_per_unit_kobo=price,
            delivery_mode="manual", is_active=True,
        )
        service.validate()
        db.session.add(service)
        record_admin_action(
            update.effective_user.id,
            "service_created",
            {"service_code": code, "name": name[:160], "service_type": service_type, "price_kobo": price},
        )
        db.session.commit()
        await update.effective_message.reply_text(
            f"Added {code}: {name}. Price: {format_naira(price)} per {unit}."
        )
    except Exception as exc:
        db.session.rollback()
        await update.effective_message.reply_text(f"Could not add service: {exc}")


async def admin_wallet_adjust_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _require_admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) < 3:
        await update.effective_message.reply_text(
            "Usage: /admin_wallet_adjust TELEGRAM_ID AMOUNT_KOBO REASON"
        )
        return
    try:
        telegram_id, amount = int(context.args[0]), int(context.args[1])
        reason = " ".join(context.args[2:]).strip()
        if not reason:
            raise ValueError("A reason is required.")
        user = User.query.filter_by(telegram_id=telegram_id).with_for_update().first()
        if user is None or amount == 0:
            raise ValueError("User not found or amount is zero.")
        if wallet_balance_kobo(user.id) + amount < 0:
            raise ValueError("Adjustment would make the wallet balance negative.")
        add_ledger_entry(
            user.id, amount, "admin_adjustment", "admin:" + secrets.token_hex(12),
            reason, update.effective_user.id,
        )
        record_admin_action(
            update.effective_user.id,
            "wallet_adjustment",
            {"customer_telegram_id": telegram_id, "amount_kobo": amount, "reason": reason[:300]},
        )
        db.session.commit()
        await update.effective_message.reply_text(
            f"Wallet updated. New balance: {format_naira(wallet_balance_kobo(user.id))}"
        )
    except Exception as exc:
        db.session.rollback()
        await update.effective_message.reply_text(f"Wallet adjustment failed: {exc}")


async def admin_order_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _require_admin(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) < 2:
        await update.effective_message.reply_text("Usage: /admin_order_status ORDER_REF STATUS [NOTE]")
        return
    try:
        order = update_order_status(
            context.args[0], context.args[1], " ".join(context.args[2:]), update.effective_user.id
        )
        await update.effective_message.reply_text(
            f"Order {order.reference} updated to {order.status}."
        )
    except Exception as exc:
        await update.effective_message.reply_text(f"Could not update order: {exc}")
