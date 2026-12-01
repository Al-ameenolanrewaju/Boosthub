from telegram import Update
from telegram.ext import ContextTypes
from app.extensions import db
from app.models import User
from app.bot.keyboards.main import main_menu
from app.services.auth import is_admin_id

WELCOME = ('Welcome to *BoostHub* 🚀\n\n'
           'Your hub for legitimate social media promotion and campaign management.\n\n'
           'Choose an option below to get started.\n'
           '_Only authorized promotional services and genuine campaigns are supported._')


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    if not tg_user or not update.effective_message:
        return
    admin_flag = is_admin_id(tg_user.id)
    user = User.query.filter_by(telegram_id=tg_user.id).first()
    if user is None:
        user = User(telegram_id=tg_user.id)
        db.session.add(user)
    user.update_from_telegram(tg_user, admin_flag)
    db.session.commit()
    await update.effective_message.reply_text(
        WELCOME, parse_mode="Markdown", reply_markup=main_menu(admin_flag)
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "BoostHub commands:\n"
        "/start — register and open the menu\n"
        "/services — browse the service catalogue\n"
        "/service CODE — view service details\n"
        "/order CODE QUANTITY URL — submit an order\n"
        "/orders — order history\n"
        "/track ORDER_REF — track an order and view its timeline\n"
        "/wallet — wallet balance\n"
        "/wallet_history — recent wallet activity\n"
        "/profile — view your account\n\n"
        "Creator network:\n"
        "/creator_apply NAME | PLATFORMS | NICHE | COUNTRY | AUDIENCE_SIZE\n"
        "/creator — view your creator profile\n"
        "/creator_tasks — view assigned campaign tasks\n"
        "/creator_accept TASK_ID or /creator_decline TASK_ID\n"
        "/creator_submit TASK_ID PROOF_URL | NOTES\n\n"
        "Administrator creator operations:\n"
        "/admin_creators — review creator applications\n"
        "/admin_creator_verify TELEGRAM_ID approve|reject\n"
        "/admin_campaign_create ORDER_REF | TITLE | INSTRUCTIONS\n"
        "/admin_campaign_assign TASK_ID CREATOR_TELEGRAM_ID\n"
        "/admin_campaign_tasks — view campaign fulfilment queue\n"
        "/admin_campaign_review TASK_ID approve|reject [NOTE]\n"
        "/help — show this help"
    )
    await update.effective_message.reply_text(message)
