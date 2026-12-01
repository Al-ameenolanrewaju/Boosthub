"""Automatic fulfilment for services routed to a configured external provider."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import or_

from app.extensions import db
from app.models import Order, Service, Provider, OrderEvent
from app.services.providers import submit_provider_order, fetch_provider_order_status
from app.services.wallet import add_ledger_entry

logger = logging.getLogger("boosthub.dispatch")
TERMINAL_STATUSES = {"completed", "cancelled", "failed", "refunded"}
REFUND_STATUSES = {"cancelled", "failed", "refunded"}


def _event(order, previous, new, note):
    db.session.add(OrderEvent(
        order_id=order.id, previous_status=previous, new_status=new,
        note=(note or "")[:500], actor_telegram_id=None,
    ))


async def dispatch_order(order_reference):
    """Claim and submit one order. Providers must honour the Idempotency-Key header."""
    order = Order.query.filter_by(reference=order_reference.upper()).with_for_update().first()
    if order is None:
        return {"state": "not_found"}
    if order.status not in {"pending", "submitting"}:
        return {"state": "skipped", "status": order.status}
    service = order.service
    provider = service.provider if service.delivery_mode == "provider" else None
    if provider is None or not provider.is_enabled:
        return {"state": "unavailable"}
    if order.provider_order_id:
        return {"state": "already_submitted", "provider_order_id": order.provider_order_id}

    stale_before = datetime.now(timezone.utc) - timedelta(minutes=2)
    if order.status == "submitting":
        updated = order.updated_at
        if updated and updated.tzinfo is None:
            updated = updated.replace(tzinfo=timezone.utc)
        if updated and updated > stale_before:
            return {"state": "already_submitting"}

    previous = order.status
    order.status = "submitting"
    order.status_note = f"Submitting automatically to {provider.name}."
    _event(order, previous, "submitting", order.status_note)
    db.session.commit()

    try:
        provider_order_id = await submit_provider_order(provider, order)
    except Exception as exc:
        db.session.rollback()
        current = Order.query.filter_by(reference=order_reference.upper()).with_for_update().first()
        if current and current.status == "submitting" and not current.provider_order_id:
            current.status = "pending"
            current.status_note = (
                f"Automatic submission attempt failed ({type(exc).__name__}). "
                "BoostHub will retry using the same idempotency reference."
            )
            _event(current, "submitting", "pending", current.status_note)
            db.session.commit()
        logger.warning("Automatic provider submission failed for order %s (%s).", order_reference, type(exc).__name__)
        return {"state": "retry", "error_type": type(exc).__name__}

    current = Order.query.filter_by(reference=order_reference.upper()).with_for_update().first()
    if current is None:
        db.session.rollback()
        return {"state": "accepted_unrecorded"}
    if current.provider_order_id:
        db.session.rollback()
        return {"state": "already_submitted", "provider_order_id": current.provider_order_id}
    current.provider_order_id = provider_order_id
    current.status = "processing"
    current.status_note = f"Automatically submitted to {provider.name}; awaiting provider updates."
    _event(current, "submitting", "processing", current.status_note)
    db.session.commit()
    return {
        "state": "submitted", "provider_order_id": provider_order_id,
        "customer_telegram_id": current.user.telegram_id,
        "order_reference": current.reference,
    }


async def poll_order_status(order_reference):
    order = Order.query.filter_by(reference=order_reference.upper()).first()
    if order is None or order.status not in {"processing", "in_progress"}:
        return None
    provider = order.service.provider
    if provider is None or not provider.is_enabled or not order.provider_order_id:
        return None
    try:
        provider_status = await fetch_provider_order_status(provider, order.provider_order_id)
    except Exception as exc:
        logger.warning("Provider status check failed for order %s (%s).", order_reference, type(exc).__name__)
        return None

    mapping = {
        "pending": "processing", "queued": "processing", "accepted": "processing",
        "processing": "processing", "in_progress": "in_progress",
        "in-progress": "in_progress", "running": "in_progress",
        "completed": "completed", "complete": "completed", "success": "completed",
        "failed": "failed", "error": "failed", "cancelled": "cancelled", "canceled": "cancelled",
    }
    new_status = mapping.get(str(provider_status).strip().lower())
    if new_status is None or new_status == order.status:
        return None

    current = Order.query.filter_by(reference=order_reference.upper()).with_for_update().first()
    if current is None or current.status in TERMINAL_STATUSES:
        db.session.rollback()
        return None
    previous = current.status
    note = f"Provider status update: {provider_status}."
    if new_status in REFUND_STATUSES:
        add_ledger_entry(
            current.user_id, current.total_kobo, "order_refund",
            f"provider-refund:{current.reference}",
            f"Automatic refund for provider-failed order {current.reference}",
        )
        note += " The order amount has been returned to your BoostHub wallet."
    current.status = new_status
    current.status_note = note[:500]
    _event(current, previous, new_status, current.status_note)
    db.session.commit()
    return {
        "order_reference": current.reference, "status": new_status,
        "customer_telegram_id": current.user.telegram_id, "note": current.status_note,
    }


async def run_provider_cycle(application, flask_app):
    """Retry queued submissions and sync provider statuses inside the existing web process."""
    with flask_app.app_context():
        references = [
            row.reference
            for row in Order.query.join(Service).join(Provider, Service.provider_id == Provider.id)
            .filter(
                Service.delivery_mode == "provider",
                Provider.is_enabled.is_(True),
                or_(
                    Order.status == "submitting",
                    (Order.status == "pending") & or_(
                        Order.status_note.like("Queued for automatic provider fulfilment%"),
                        Order.status_note.like("Automatic submission attempt failed%"),
                    ),
                ),
            )
            .order_by(Order.created_at.asc()).limit(20).all()
        ]
    for reference in references:
        with flask_app.app_context():
            result = await dispatch_order(reference)
        if result and result.get("state") == "submitted":
            try:
                await application.bot.send_message(
                    chat_id=result["customer_telegram_id"],
                    text=(
                        f"Your BoostHub order {result['order_reference']} has been submitted "
                        "automatically and is now processing. Use /track "
                        f"{result['order_reference']} for updates."
                    ),
                )
            except Exception:
                logger.exception("Could not notify customer about submitted order %s.", reference)

    with flask_app.app_context():
        references = [
            row.reference
            for row in Order.query.filter(
                Order.status.in_(["processing", "in_progress"]),
                Order.provider_order_id.isnot(None),
            ).order_by(Order.updated_at.asc()).limit(50).all()
        ]
    for reference in references:
        with flask_app.app_context():
            update = await poll_order_status(reference)
        if update:
            try:
                await application.bot.send_message(
                    chat_id=update["customer_telegram_id"],
                    text=(
                        f"BoostHub order {update['order_reference']} update: "
                        f"{update['status'].replace('_', ' ').title()}\n{update['note']}\n"
                        f"Track: /track {update['order_reference']}"
                    ),
                )
            except Exception:
                logger.exception("Could not notify customer about order update %s.", reference)


async def provider_monitor(application, flask_app):
    while True:
        try:
            await run_provider_cycle(application, flask_app)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Automatic provider cycle failed.")
        await asyncio.sleep(60)
