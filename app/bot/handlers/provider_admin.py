import os

from telegram import Update
from telegram.ext import ContextTypes

from app.extensions import db
from app.models import Provider, Service
from app.services.auth import is_admin_id
from app.services.audit import record_admin_action
from app.services.providers import (
    validate_provider_endpoint, validate_credential_env_name,
)


def _authorized(update):
    return bool(update.effective_user and is_admin_id(update.effective_user.id))


async def admin_providers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    rows = Provider.query.order_by(Provider.id.asc()).all()
    if not rows:
        await update.effective_message.reply_text("No providers configured.")
        return
    lines = ["Configured providers (credentials are never displayed):"]
    for provider in rows:
        credential_ready = bool(os.getenv(provider.api_key_env, "").strip())
        lines.append(
            f"\nID {provider.id} · {provider.name}"
            f"\nAdapter: {provider.adapter_type}"
            f"\nStatus: {'enabled' if provider.is_enabled else 'disabled'}"
            f" · Credential: {'configured' if credential_ready else 'missing'}"
            f"\nEndpoint: {provider.endpoint_url}"
        )
    await update.effective_message.reply_text("\n".join(lines)[:4000])


async def admin_provider_add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) not in {3, 4}:
        await update.effective_message.reply_text(
            "Usage: /admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT_SECONDS]\n"
            "Provider is created disabled. Add the secret value to Render Environment separately."
        )
        return
    name, endpoint, env_name = context.args[:3]
    try:
        timeout = int(context.args[3]) if len(context.args) == 4 else 20
        if not 3 <= timeout <= 60:
            raise ValueError("Timeout must be between 3 and 60 seconds.")
        validate_provider_endpoint(endpoint)
        validate_credential_env_name(env_name)
        if Provider.query.filter_by(name=name.replace("_", " ")).first():
            raise ValueError("A provider with that name already exists.")
        provider = Provider(
            name=name.replace("_", " ")[:120],
            adapter_type="generic_json",
            endpoint_url=endpoint,
            api_key_env=env_name,
            is_enabled=False,
            timeout_seconds=timeout,
        )
        db.session.add(provider)
        db.session.flush()
        record_admin_action(
            update.effective_user.id, "provider_created",
            {
                "provider_id": provider.id, "provider_name": provider.name,
                "endpoint_url": provider.endpoint_url,
                "credential_env_name": provider.api_key_env, "enabled": False,
            },
        )
        db.session.commit()
        await update.effective_message.reply_text(
            f"Provider {provider.name} created disabled (ID {provider.id}).\n"
            f"Add {env_name} to Render Environment, then enable it with "
            f"/admin_provider_toggle {provider.id} on."
        )
    except Exception as exc:
        db.session.rollback()
        await update.effective_message.reply_text(f"Provider was not created: {exc}")


async def admin_provider_toggle_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2:
        await update.effective_message.reply_text("Usage: /admin_provider_toggle PROVIDER_ID on|off")
        return
    try:
        provider_id = int(context.args[0])
        action = context.args[1].lower()
        if action not in {"on", "off"}:
            raise ValueError("Choose on or off.")
        provider = Provider.query.filter_by(id=provider_id).with_for_update().first()
        if provider is None:
            raise ValueError("Provider not found.")
        if action == "on":
            validate_provider_endpoint(provider.endpoint_url)
            validate_credential_env_name(provider.api_key_env)
            if not os.getenv(provider.api_key_env, "").strip():
                raise ValueError(
                    f"Render environment variable {provider.api_key_env} is missing. "
                    "Add its secret value in Render before enabling this provider."
                )
        provider.is_enabled = action == "on"
        record_admin_action(
            update.effective_user.id, "provider_status_changed",
            {"provider_id": provider.id, "provider_name": provider.name, "enabled": provider.is_enabled},
        )
        db.session.commit()
        await update.effective_message.reply_text(
            f"Provider {provider.name} is now {'enabled' if provider.is_enabled else 'disabled'}."
        )
    except Exception as exc:
        db.session.rollback()
        await update.effective_message.reply_text(f"Provider setting was not changed: {exc}")


async def admin_service_provider_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        await update.effective_message.reply_text("Not authorized.")
        return
    if len(context.args) != 2:
        await update.effective_message.reply_text(
            "Usage: /admin_service_provider SERVICE_CODE PROVIDER_ID"
        )
        return
    try:
        code, provider_id = context.args[0].upper(), int(context.args[1])
        service = Service.query.filter_by(code=code).with_for_update().first()
        provider = Provider.query.filter_by(id=provider_id).first()
        if service is None or provider is None:
            raise ValueError("Service or provider not found.")
        if not provider.is_enabled:
            raise ValueError("Enable the provider before assigning it to a service.")
        service.provider_id = provider.id
        service.delivery_mode = "provider"
        service.validate()
        record_admin_action(
            update.effective_user.id, "service_provider_assigned",
            {"service_code": service.code, "provider_id": provider.id, "automatic": True},
        )
        db.session.commit()
        await update.effective_message.reply_text(
            f"Service {service.code} is now configured for automatic fulfilment through "
            f"{provider.name}. New orders will be submitted and status-checked automatically."
        )
    except Exception as exc:
        db.session.rollback()
        await update.effective_message.reply_text(f"Provider assignment failed: {exc}")
