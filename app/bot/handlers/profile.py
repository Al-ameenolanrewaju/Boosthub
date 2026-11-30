from telegram import Update
from telegram.ext import ContextTypes
from app.models import User
from app.services.auth import is_admin_id

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    user = User.query.filter_by(telegram_id=tg_user.id).first()
    if not user:
        await update.effective_message.reply_text('Please run /start first to register.')
        return
    username = '@' + user.username if user.username else 'Not set'
    registered = user.created_at.strftime('%Y-%m-%d') if user.created_at else 'Unknown'
    await update.effective_message.reply_text(
        '👤 *Your BoostHub profile*\n\n'
        f'Name: {user.first_name}\nUsername: {username}\n'
        f'Telegram ID: `{user.telegram_id}`\n'
        f'Account type: {"Administrator" if user.is_admin else "Customer"}\nRegistered: {registered}',
        parse_mode='Markdown')

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin_id(update.effective_user.id):
        await update.effective_message.reply_text('⛔ You are not authorized to use admin commands.')
        return
    await update.effective_message.reply_text(
        '🛡 *BoostHub administrator access confirmed.*\n\n'
        'Phase 1 admin access is active. Management tools will be added in later phases.',
        parse_mode='Markdown')
