from telegram.ext import Application, CommandHandler, CallbackQueryHandler

from .handlers.start import start, help_command
from .handlers.menu import menu_callback
from .handlers.profile import profile, admin
from .handlers.orders import services_command, order_command, orders_command, wallet_command
from .handlers.customer import service_details_command, track_order_command, wallet_history_command
from .handlers.admin import (
    admin_services_command, admin_add_service_command,
    admin_wallet_adjust_command, admin_order_status_command,
)
from .handlers.provider_admin import (
    admin_providers_command, admin_provider_add_command,
    admin_provider_toggle_command, admin_service_provider_command,
    admin_submit_provider_command,
)
from .handlers.admin_ops import (
    admin_orders_command, admin_order_details_command, admin_user_command,
    admin_user_status_command, admin_service_toggle_command,
    admin_stats_command, admin_audit_command,
)
from .handlers.creators import (
    creator_apply_command, creator_profile_command, creator_tasks_command,
    creator_accept_command, creator_decline_command, creator_submit_command,
    admin_creators_command, admin_creator_verify_command,
    admin_campaign_create_command, admin_campaign_assign_command,
    admin_campaign_tasks_command, admin_campaign_review_command,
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
    application.add_handler(CommandHandler("service", service_details_command))
    application.add_handler(CommandHandler("track", track_order_command))
    application.add_handler(CommandHandler("wallet_history", wallet_history_command))
    application.add_handler(CommandHandler("creator_apply", creator_apply_command))
    application.add_handler(CommandHandler("creator", creator_profile_command))
    application.add_handler(CommandHandler("creator_tasks", creator_tasks_command))
    application.add_handler(CommandHandler("creator_accept", creator_accept_command))
    application.add_handler(CommandHandler("creator_decline", creator_decline_command))
    application.add_handler(CommandHandler("creator_submit", creator_submit_command))
    application.add_handler(CommandHandler("admin_services", admin_services_command))
    application.add_handler(CommandHandler("admin_service_add", admin_add_service_command))
    application.add_handler(CommandHandler("admin_wallet_adjust", admin_wallet_adjust_command))
    application.add_handler(CommandHandler("admin_order_status", admin_order_status_command))
    application.add_handler(CommandHandler("admin_orders", admin_orders_command))
    application.add_handler(CommandHandler("admin_order_details", admin_order_details_command))
    application.add_handler(CommandHandler("admin_user", admin_user_command))
    application.add_handler(CommandHandler("admin_user_status", admin_user_status_command))
    application.add_handler(CommandHandler("admin_service_toggle", admin_service_toggle_command))
    application.add_handler(CommandHandler("admin_stats", admin_stats_command))
    application.add_handler(CommandHandler("admin_audit", admin_audit_command))
    application.add_handler(CommandHandler("admin_providers", admin_providers_command))
    application.add_handler(CommandHandler("admin_provider_add", admin_provider_add_command))
    application.add_handler(CommandHandler("admin_provider_toggle", admin_provider_toggle_command))
    application.add_handler(CommandHandler("admin_service_provider", admin_service_provider_command))
    application.add_handler(CommandHandler("admin_submit_provider", admin_submit_provider_command))
    application.add_handler(CommandHandler("admin_creators", admin_creators_command))
    application.add_handler(CommandHandler("admin_creator_verify", admin_creator_verify_command))
    application.add_handler(CommandHandler("admin_campaign_create", admin_campaign_create_command))
    application.add_handler(CommandHandler("admin_campaign_assign", admin_campaign_assign_command))
    application.add_handler(CommandHandler("admin_campaign_tasks", admin_campaign_tasks_command))
    application.add_handler(CommandHandler("admin_campaign_review", admin_campaign_review_command))
    application.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:"))
    return application
