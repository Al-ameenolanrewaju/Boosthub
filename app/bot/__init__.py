from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from .handlers.start import start, help_command
from .handlers.menu import menu_callback
from .handlers.profile import profile, admin
from .handlers.orders import services_command, order_command, orders_command, wallet_command
from .handlers.admin import (
    admin_services_command, admin_add_service_command,
    admin_wallet_adjust_command, admin_order_status_command,
)

def build_bot(token):
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("menu", start))
    application.add_handler(CommandHandler("profile", profile))
    application.add_handler(CommandHandler("admin", admin))
    application.add_handler(CommandHandler("services", services_command))
    application.add_handler(CommandHandler("order", order_command))
    application.add_handler(CommandHandler("orders", orders_command))
    application.add_handler(CommandHandler("wallet", wallet_command))
    application.add_handler(CommandHandler("admin_services", admin_services_command))
    application.add_handler(CommandHandler("admin_service_add", admin_add_service_command))
    application.add_handler(CommandHandler("admin_wallet_adjust", admin_wallet_adjust_command))
    application.add_handler(CommandHandler("admin_order_status", admin_order_status_command))
    application.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:"))
    return application
