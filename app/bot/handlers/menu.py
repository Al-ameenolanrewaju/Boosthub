from telegram import Update
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from app.models import User, Service, Order
from app.bot.keyboards.main import main_menu
from app.services.wallet import wallet_balance_kobo, format_naira


MESSAGES = {
    "profile": "👤 Use /profile to view your registered Telegram account.",
    "referral": "🎁 Referral programme will be introduced in a later release.",
    "support": "💬 Please contact the bot administrator during the beta.",
    "admin": (
        "🛡 Admin tools\n/admin_stats — platform overview\n"
        "/admin_orders — review orders\n/admin_services — manage services\n"
        "/admin_audit — view administrator activity"
    ),
}


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = (query.data or "").partition(":")[2]
    user = User.query.filter_by(telegram_id=query.from_user.id).first()
    is_admin = bool(user and user.is_admin)
    if key == "admin" and not is_admin:
        await query.edit_message_text("You are not authorized to access this area.")
        return
    if key == "services":
        rows = Service.query.filter_by(is_active=True).order_by(Service.category_id, Service.code).limit(30).all()
        if not rows:
            body = "No services are published yet. Please check back later."
        else:
            body = "\n".join(
                [f"{s.code} — {s.name} · {format_naira(s.price_per_unit_kobo)} per {s.unit_label}\nDetails: /service {s.code}" for s in rows]
            ) + "\n\nPlace an order with /order CODE QUANTITY https://destination-url"
    elif key == "orders":
        if not user:
            body = "Send /start first to register."
        else:
            rows = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).limit(8).all()
            body = "No orders yet." if not rows else "\n".join(
                [f"{o.reference} · {o.service.name} · {o.status}\nTrack: /track {o.reference}" for o in rows]
            )
    elif key == "wallet":
        body = "Send /start first to register." if not user else (
            f"Wallet balance: {format_naira(wallet_balance_kobo(user.id))}\n"
            "Wallet funding is not enabled yet; no payment is collected in this beta.\n"
            "Use /wallet_history for recent activity."
        )
    else:
        body = MESSAGES.get(key, "Please choose an option.")
    try:
        await query.edit_message_text(body[:4000], reply_markup=main_menu(is_admin))
    except BadRequest as exc:
        if "Message is not modified" not in str(exc):
            raise
