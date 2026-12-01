from telegram import Update
from telegram.ext import ContextTypes

from app.models import User
from app.services.auth import is_admin_id


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    user = User.query.filter_by(telegram_id=tg_user.id).first()
    if not user:
        await update.effective_message.reply_text("Please run /start first to register.")
        return
    username = "@" + user.username if user.username else "Not set"
    registered = user.created_at.strftime("%Y-%m-%d") if user.created_at else "Unknown"
    await update.effective_message.reply_text(
        "👤 *Your BoostHub profile*\n\n"
        f"Name: {user.first_name}\nUsername: {username}\n"
        f"Telegram ID: `{user.telegram_id}`\n"
        f"Account type: {'Administrator' if user.is_admin else 'Customer'}\n"
        f"Account status: {'Active' if user.is_active else 'Suspended'}\n"
        f"Registered: {registered}",
        parse_mode="Markdown",
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin_id(update.effective_user.id):
        await update.effective_message.reply_text("⛔ You are not authorized to use admin commands.")
        return
    await update.effective_message.reply_text(
        "🛡 *BoostHub administrator tools*\n\n"
        "/admin_stats — platform overview\n"
        "/admin_orders [status] — latest orders\n"
        "/admin_order_details REF — order details and history\n"
        "/admin_order_status REF STATUS [NOTE] — update an order\n"
        "/admin_services — list services\n"
        "/admin_service_add — create a service\n"
        "/admin_service_toggle CODE on|off — publish or hide a service\n"
        "/admin_user TELEGRAM_ID — inspect a customer\n"
        "/admin_user_status TELEGRAM_ID active|suspend — manage access\n"
        "/admin_wallet_adjust TELEGRAM_ID KOBO REASON — adjust a test wallet\n"
        "/admin_audit [1-20] — recent administrator actions\n\n"
        "*Provider fulfilment*\n"
        "/admin_providers — list providers\n"
        "/admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT] — add disabled provider\n"
        "/admin_provider_toggle ID on|off — enable or disable provider\n"
        "/admin_service_provider CODE PROVIDER_ID — assign provider to service\n"
        "/admin_submit_provider ORDER_REF — manually submit an order",
        parse_mode="Markdown",
    )
