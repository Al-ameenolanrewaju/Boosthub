from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from .handlers.start import start, help_command
from .handlers.menu import menu_callback
from .handlers.profile import profile, admin

def build_bot(token):
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(CommandHandler('menu', start))
    application.add_handler(CommandHandler('profile', profile))
    application.add_handler(CommandHandler('admin', admin))
    application.add_handler(CallbackQueryHandler(menu_callback, pattern=r'^menu:'))
    return application
