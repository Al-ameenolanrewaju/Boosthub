import json
from sqlalchemy import func
from telegram import Update
from telegram.ext import ContextTypes

from app.extensions import db
from app.models import AdminAuditLog, User, Service, Order, OrderEvent, WalletTransaction
from app.services.auth import is_admin_id
from app.services.audit import record_admin_action
from app.services.wallet import wallet_balance_kobo, format_naira


def _authorized(update):
    return bool(update.effective_user and is_admin_id(update.effective_user.id))


async def admin_orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    status = context.args[0].lower() if context.args else None
    query = Order.query.order_by(Order.created_at.desc())
    if status:
        if status not in {"pending", "processing", "in_progress", "completed", "cancelled", "failed", "refunded"}:
            await update.effective_message.reply_text(
                "Unknown status. Use pending, processing, in_progress, completed, cancelled, failed or refunded."
            )
            return
        query = query.filter_by(status=status)
    rows = query.limit(20).all()
    if not rows:
        await update.effective_message.reply_text("No matching orders.")
        return
    lines = [f"Latest orders ({status or 'all statuses'}):"]
    for order in rows:
        lines.append(
            f"\n{order.reference} · {order.status}\n"
            f"{order.service.name} · {format_naira(order.total_kobo)}\n"
            f"Customer Telegram ID: {order.user.telegram_id}"
        )
    await update.effective_message.reply_text("\n".join(lines))


async def admin_order_details_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 1:
        await update.effective_message.reply_text("Usage: /admin_order_details ORDER_REF")
        return
    order = Order.query.filter_by(reference=context.args[0].upper()).first()
    if order is None:
        await update.effective_message.reply_text("Order not found.")
        return
    events = OrderEvent.query.filter_by(order_id=order.id).order_by(OrderEvent.created_at.asc()).all()
    lines = [
        f"Order {order.reference}",
        f"Status: {order.status}",
        f"Service: {order.service.code} — {order.service.name}",
        f"Quantity: {order.quantity} {order.service.unit_label}",
        f"Total: {format_naira(order.total_kobo)}",
        f"Customer: {order.user.first_name} (Telegram ID {order.user.telegram_id})",
        f"Destination: {order.target_url}",
        f"Created: {order.created_at}",
        f"Note: {order.status_note or '—'}",
        "",
        "Status history:",
    ]
    lines.extend(
        f"{event.previous_status or 'new'} → {event.new_status}: {event.note or '—'}"
        for event in events
    )
    message = "\n".join(lines)
    # Telegram text messages are limited to 4096 characters.
    await update.effective_message.reply_text(message[:4000])


async def admin_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 1:
        await update.effective_message.reply_text("Usage: /admin_user TELEGRAM_ID")
        return
    try:
        telegram_id = int(context.args[0])
    except ValueError:
        await update.effective_message.reply_text("Telegram ID must be a number.")
        return
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if user is None:
        await update.effective_message.reply_text("Customer not found.")
        return
    order_count = Order.query.filter_by(user_id=user.id).count()
    balance = wallet_balance_kobo(user.id)
    username = f"@{user.username}" if user.username else "Not set"
    await update.effective_message.reply_text(
        f"Customer: {user.first_name} {user.last_name or ''}".strip()
        + f"\nTelegram ID: {user.telegram_id}"
        + f"\nUsername: {username}"
        + f"\nAccount: {'active' if user.is_active else 'suspended'}"
        + f"\nAdmin: {'yes' if user.is_admin else 'no'}"
        + f"\nOrders: {order_count}"
        + f"\nWallet: {format_naira(balance)}"
        + f"\nJoined: {user.created_at}"
        + f"\nLast seen: {user.last_seen_at}"
    )


async def admin_user_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2:
        await update.effective_message.reply_text("Usage: /admin_user_status TELEGRAM_ID active|suspend")
        return
    try:
        telegram_id = int(context.args[0])
    except ValueError:
        await update.effective_message.reply_text("Telegram ID must be a number.")
        return
    action = context.args[1].lower()
    if action not in {"active", "suspend"}:
        await update.effective_message.reply_text("Choose active or suspend.")
        return
    user = User.query.filter_by(telegram_id=telegram_id).with_for_update().first()
    if user is None:
        await update.effective_message.reply_text("Customer not found.")
        return
    if user.telegram_id == update.effective_user.id:
        await update.effective_message.reply_text("You cannot suspend your own administrator account.")
        return
    user.is_active = action == "active"
    record_admin_action(
        update.effective_user.id,
        "customer_status_changed",
        {"customer_telegram_id": telegram_id, "new_status": action},
    )
    db.session.commit()
    await update.effective_message.reply_text(f"Customer {telegram_id} is now {action}.")


async def admin_service_toggle_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2:
        await update.effective_message.reply_text("Usage: /admin_service_toggle CODE on|off")
        return
    code, action = context.args[0].upper(), context.args[1].lower()
    if action not in {"on", "off"}:
        await update.effective_message.reply_text("Choose on or off.")
        return
    service = Service.query.filter_by(code=code).with_for_update().first()
    if service is None:
        await update.effective_message.reply_text("Service not found.")
        return
    service.is_active = action == "on"
    record_admin_action(
        update.effective_user.id,
        "service_visibility_changed",
        {"service_code": code, "is_active": service.is_active},
    )
    db.session.commit()
    await update.effective_message.reply_text(f"Service {code} is now {'active' if service.is_active else 'disabled'}.")


async def admin_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    customers = User.query.filter_by(is_admin=False).count()
    active_customers = User.query.filter_by(is_admin=False, is_active=True).count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status="pending").count()
    completed_orders = Order.query.filter_by(status="completed").count()
    active_services = Service.query.filter_by(is_active=True).count()
    ledger_net = db.session.query(func.coalesce(func.sum(WalletTransaction.amount_kobo), 0)).scalar() or 0
    await update.effective_message.reply_text(
        "BoostHub overview"
        f"\nCustomers: {customers} ({active_customers} active)"
        f"\nOrders: {total_orders}"
        f"\nPending orders: {pending_orders}"
        f"\nCompleted orders: {completed_orders}"
        f"\nActive services: {active_services}"
        f"\nNet wallet ledger: {format_naira(int(ledger_net))}"
    )


async def admin_audit_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    try:
        limit = int(context.args[0]) if context.args else 10
    except ValueError:
        await update.effective_message.reply_text("Usage: /admin_audit [1-20]")
        return
    limit = max(1, min(limit, 20))
    rows = AdminAuditLog.query.order_by(AdminAuditLog.created_at.desc()).limit(limit).all()
    if not rows:
        await update.effective_message.reply_text("No administrator actions have been recorded yet.")
        return
    lines = ["Recent administrator activity:"]
    for row in rows:
        lines.append(
            f"\n{row.created_at} · Admin {row.admin_telegram_id}"
            f"\n{row.action}: {(row.details or '')[:300]}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])
