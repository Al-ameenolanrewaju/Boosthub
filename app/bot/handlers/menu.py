from telegram import Update
from telegram.ext import ContextTypes
from app.models import User
from app.bot.keyboards.main import main_menu

MESSAGES = {
    'services': '🛍 *Services*\nThe catalogue is being prepared. Only verified promotional campaigns will be listed.',
    'orders': '🧾 *My orders*\nOrder tracking will be available after the order engine is introduced.',
    'wallet': '💳 *My wallet*\nWallet funding will be enabled after payment integration and reconciliation tests.',
    'profile': '👤 Use /profile to view your registered Telegram account.',
    'referral': '🎁 *Referral programme*\nReferral links will be available in a later release.',
    'support': '💬 *Support*\nPlease contact the bot administrator during the beta.',
    'admin': '🛡 *Admin area*\nAdministrative tools will be introduced in later phases.',
}

async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = (query.data or '').partition(':')[2]
    user = User.query.filter_by(telegram_id=query.from_user.id).first()
    is_admin = bool(user and user.is_admin)
    if key == 'admin' and not is_admin:
        await query.edit_message_text('You are not authorized to access this area.')
        return
    await query.edit_message_text(MESSAGES.get(key, 'Please choose an option.'), parse_mode='Markdown', reply_markup=main_menu(is_admin))
