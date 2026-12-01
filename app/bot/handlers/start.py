from telegram import Update
from telegram.ext import ContextTypes

from app.services.auth import is_admin_id


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user is None:
        return
    from app.models import User
    from app.extensions import db

    record = User.query.filter_by(telegram_id=user.id).first()
    if record is None:
        record = User(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name or "Customer",
            last_name=user.last_name,
        )
        db.session.add(record)
    else:
        record.username = user.username
        record.first_name = user.first_name or record.first_name
        record.last_name = user.last_name
    record.last_seen_at = db.func.now()
    db.session.commit()

    await update.effective_message.reply_text(
        "Welcome to BoostHub.\n\n"
        "Use /services to browse available services.\n"
        "Use /service CODE to view details.\n"
        "Use /order CODE QUANTITY URL to place an order.\n"
        "Use /orders and /track ORDER_REF to follow campaigns.\n"
        "Use /wallet to check your wallet.\n"
        + ("\nAdministrator access is enabled for this account." if is_admin_id(user.id) else "")
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "BoostHub commands:\n"
        "/start — register or open the main menu\n"
        "/services — browse services\n"
        "/service CODE — view service details\n"
        "/order CODE QUANTITY URL — place an order\n"
        "/orders — view recent orders\n"
        "/track ORDER_REF — track an order\n"
        "/wallet — view wallet balance\n"
        "/wallet_history — view wallet activity\n"
        "/admin — administrator menu"
    )
