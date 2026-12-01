from telegram import Update
from telegram.ext import ContextTypes

from app.models import User, Service, Order, OrderEvent, WalletTransaction
from app.services.wallet import wallet_balance_kobo, format_naira


STATUS_LABELS = {
    "pending": "Awaiting automatic dispatch",
    "submitting": "Submitting to fulfilment provider",
    "processing": "Provider accepted; processing",
    "in_progress": "Campaign in progress",
    "completed": "Completed",
    "cancelled": "Cancelled",
    "failed": "Could not be fulfilled",
    "refunded": "Refunded",
}


def _customer(update):
    if not update.effective_user:
        return None
    return User.query.filter_by(telegram_id=update.effective_user.id).first()


async def service_details_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 1:
        await update.effective_message.reply_text("Usage: /service SERVICE_CODE")
        return
    service = Service.query.filter_by(code=context.args[0].upper(), is_active=True).first()
    if service is None:
        await update.effective_message.reply_text("That service is not available.")
        return
    delivery = "Automatic provider fulfilment" if service.delivery_mode == "provider" else "Not yet automated"
    await update.effective_message.reply_text(
        f"{service.name}\n"
        f"Code: {service.code}\n"
        f"Category: {service.category.name}\n"
        f"Description: {service.description or 'Details available on request.'}\n"
        f"Price: {format_naira(service.price_per_unit_kobo)} per {service.unit_label}\n"
        f"Quantity: {service.min_quantity}–{service.max_quantity}\n"
        f"Fulfilment: {delivery}\n\n"
        f"Order format: /order {service.code} QUANTITY https://destination-url"
    )


async def track_order_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = _customer(update)
    if user is None:
        await update.effective_message.reply_text("Send /start first to register.")
        return
    if len(context.args) != 1:
        await update.effective_message.reply_text("Usage: /track ORDER_REFERENCE")
        return
    order = Order.query.filter_by(
        reference=context.args[0].upper(), user_id=user.id
    ).first()
    if order is None:
        await update.effective_message.reply_text("We couldn't find that order in your account.")
        return
    events = OrderEvent.query.filter_by(order_id=order.id).order_by(OrderEvent.created_at.asc()).all()
    lines = [
        f"Order {order.reference}",
        f"Service: {order.service.name}",
        f"Quantity: {order.quantity} {order.service.unit_label}",
        f"Amount: {format_naira(order.total_kobo)}",
        f"Status: {STATUS_LABELS.get(order.status, order.status.replace('_', ' ').title())}",
        f"Provider reference: {order.provider_order_id or 'Not assigned yet'}",
        f"Last update: {order.status_note or 'No update provided yet.'}",
        "",
        "Order timeline:",
    ]
    for event in events:
        label = STATUS_LABELS.get(event.new_status, event.new_status.replace("_", " ").title())
        lines.append(f"• {event.created_at:%Y-%m-%d %H:%M} — {label}")
        if event.note:
            lines.append(f"  {event.note}")
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def wallet_history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = _customer(update)
    if user is None:
        await update.effective_message.reply_text("Send /start first to register.")
        return
    try:
        limit = int(context.args[0]) if context.args else 5
    except ValueError:
        await update.effective_message.reply_text("Usage: /wallet_history [1-10]")
        return
    limit = max(1, min(limit, 10))
    rows = WalletTransaction.query.filter_by(user_id=user.id).order_by(
        WalletTransaction.created_at.desc()
    ).limit(limit).all()
    if not rows:
        await update.effective_message.reply_text("No wallet transactions have been recorded.")
        return
    lines = [
        f"Wallet balance: {format_naira(wallet_balance_kobo(user.id))}",
        "Recent wallet activity:",
    ]
    for row in rows:
        direction = "Credit" if row.amount_kobo > 0 else "Debit"
        lines.append(
            f"\n{row.created_at:%Y-%m-%d %H:%M} · {direction} "
            f"{format_naira(abs(row.amount_kobo))}\n{row.description}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])
