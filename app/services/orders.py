from urllib.parse import urlparse
from sqlalchemy import select

from app.extensions import db
from app.models import User, Service, Order, OrderEvent
from app.models.order import new_order_reference
from app.services.audit import record_admin_action
from app.services.wallet import wallet_balance_kobo, add_ledger_entry


def valid_target_url(value):
    parsed = urlparse((value or "").strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def create_customer_order(telegram_id, service_code, quantity, target_url):
    if not valid_target_url(target_url):
        raise ValueError("Please provide a valid http:// or https:// destination URL.")
    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")
    try:
        user = db.session.execute(
            select(User).where(User.telegram_id == int(telegram_id)).with_for_update()
        ).scalar_one_or_none()
        if user is None or not user.is_active:
            raise ValueError("Your account is not registered or is inactive. Send /start first.")
        service = Service.query.filter_by(code=service_code.upper(), is_active=True).first()
        if service is None:
            raise ValueError("That service code does not exist or is currently unavailable.")
        if quantity < service.min_quantity or quantity > service.max_quantity:
            raise ValueError(
                f"Quantity must be between {service.min_quantity} and {service.max_quantity}."
            )
        service.validate()
        total = int(service.price_per_unit_kobo) * int(quantity)
        if total <= 0:
            raise ValueError("This service is not currently priced for ordering.")
        if wallet_balance_kobo(user.id) < total:
            raise ValueError(
                "Insufficient wallet balance. Please contact support; online funding is not enabled yet."
            )
        status_note = (
            "Queued for automatic provider fulfilment."
            if service.delivery_mode == "provider"
            else "Order received; awaiting service configuration."
        )
        order = Order(
            reference=new_order_reference(), user_id=user.id, service_id=service.id,
            target_url=target_url.strip(), quantity=quantity,
            unit_price_kobo=service.price_per_unit_kobo, total_kobo=total,
            status="pending", status_note=status_note,
        )
        db.session.add(order)
        db.session.flush()
        add_ledger_entry(
            user.id, -total, "order_debit", f"order:{order.reference}",
            f"Payment reserved for order {order.reference}",
        )
        db.session.add(OrderEvent(
            order_id=order.id, previous_status=None, new_status="pending",
            note="Order submitted by customer.", actor_telegram_id=telegram_id,
        ))
        db.session.commit()
        return order
    except Exception:
        db.session.rollback()
        raise


def update_order_status(reference, new_status, note, actor_telegram_id):
    allowed = {"processing", "in_progress", "completed", "cancelled", "failed", "refunded"}
    status = (new_status or "").lower()
    if status not in allowed:
        raise ValueError(
            "Unsupported status. Use processing, in_progress, completed, cancelled, failed or refunded."
        )
    try:
        order = Order.query.filter_by(reference=reference.upper()).with_for_update().first()
        if order is None:
            raise ValueError("Order reference not found.")
        previous = order.status
        if previous in {"completed", "cancelled", "failed", "refunded"}:
            raise ValueError(f"Order is already {previous} and cannot be changed.")
        refunded = status in {"cancelled", "failed", "refunded"}
        if refunded:
            add_ledger_entry(
                order.user_id, order.total_kobo, "order_refund",
                f"refund:{order.reference}", f"Refund for order {order.reference}",
                actor_telegram_id,
            )
        order.status = status
        order.status_note = (note or f"Order status changed to {status}.")[:500]
        db.session.add(OrderEvent(
            order_id=order.id, previous_status=previous, new_status=status,
            note=order.status_note, actor_telegram_id=actor_telegram_id,
        ))
        record_admin_action(
            actor_telegram_id,
            "order_status_changed",
            {
                "order_reference": order.reference,
                "previous_status": previous,
                "new_status": status,
                "refund_issued": refunded,
                "refund_kobo": order.total_kobo if refunded else 0,
            },
        )
        db.session.commit()
        return order
    except Exception:
        db.session.rollback()
        raise
