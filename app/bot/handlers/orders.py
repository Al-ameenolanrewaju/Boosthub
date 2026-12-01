from telegram import Update
from telegram.ext import ContextTypes

from app.models import User, Service, Order
from app.services.orders import create_customer_order
from app.services.dispatch import dispatch_order
from app.services.wallet import wallet_balance_kobo, format_naira


async def services_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = Service.query.filter_by(is_active=True).order_by(Service.category_id, Service.code).limit(40).all()
    if not rows:
        await update.effective_message.reply_text(
            "The service catalogue is being prepared. Please check again later."
        )
        return
    lines = ["🛍 BoostHub services"]
    current_category = None
    for item in rows:
        category_name = item.category.name if item.category else "Other services"
        if category_name != current_category:
            current_category = category_name
            lines.append(f"\n{current_category}")
        delivery = "Automatic provider fulfilment" if item.delivery_mode == "provider" else "Not yet automated"
        lines.append(
            f"{item.code} — {item.name}\n"
            f"{format_naira(item.price_per_unit_kobo)} per {item.unit_label} "
            f"· quantity {item.min_quantity}–{item.max_quantity}\n"
            f"Fulfilment: {delivery}"
        )
    lines.append("\nView details: /service CODE")
    lines.append("Place an order: /order CODE QUANTITY URL")
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def order_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 3:
        await update.effective_message.reply_text(
            "Usage: /order SERVICE_CODE QUANTITY https://destination-url"
        )
        return
    code, raw_quantity, target_url = context.args
    try:
        quantity = int(raw_quantity)
        order = create_customer_order(update.effective_user.id, code, quantity, target_url)
        if order.service.delivery_mode == "provider":
            result = await dispatch_order(order.reference)
            if result["state"] == "submitted":
                message = (
                    "✅ Order received and automatically submitted!\n"
                    f"Reference: {order.reference}\nProvider reference: {result['provider_order_id']}\n"
                    "Status: Processing."
                )
            elif result["state"] in {"retry", "already_submitting"}:
                message = (
                    "✅ Order received. Automatic provider submission is being retried safely.\n"
                    f"Reference: {order.reference}\nStatus: Awaiting provider acknowledgement."
                )
            elif result["state"] == "unavailable":
                message = (
                    "✅ Order received, but automatic fulfilment is not currently available. "
                    "No provider was contacted.\n"
                    f"Reference: {order.reference}"
                )
            else:
                message = f"Order received. Reference: {order.reference}\nStatus: {result['state']}."
        else:
            message = (
                "✅ Order received. This service is not connected to automatic fulfilment yet.\n"
                f"Reference: {order.reference}\nStatus: Awaiting service configuration."
            )
        await update.effective_message.reply_text(
            f"{message}\nService: {order.service.name}\nQuantity: {order.quantity}\n"
            f"Amount: {format_naira(order.total_kobo)}\n\n"
            f"Track progress with /track {order.reference}"
        )
    except (ValueError, TypeError) as exc:
        await update.effective_message.reply_text(f"Could not create order: {exc}")


async def orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = User.query.filter_by(telegram_id=update.effective_user.id).first()
    if not user:
        await update.effective_message.reply_text("Send /start first to register.")
        return
    rows = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).limit(10).all()
    if not rows:
        await update.effective_message.reply_text(
            "You have no orders yet. Use /services to browse the catalogue."
        )
        return
    lines = ["Your latest orders:"]
    for order in rows:
        lines.append(
            f"\n{order.reference} · {order.service.name}\n"
            f"{format_naira(order.total_kobo)} · {order.status}\n"
            f"Track: /track {order.reference}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def wallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = User.query.filter_by(telegram_id=update.effective_user.id).first()
    if not user:
        await update.effective_message.reply_text("Send /start first to register.")
        return
    balance = wallet_balance_kobo(user.id)
    await update.effective_message.reply_text(
        f"Wallet balance: {format_naira(balance)}\n\n"
        "Wallet funding is not enabled yet. No payment will be collected in this beta.\n"
        "Use /wallet_history to view recent wallet activity."
    )
