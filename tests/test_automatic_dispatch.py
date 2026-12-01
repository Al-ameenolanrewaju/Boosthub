import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app import create_app
from app.extensions import db
from app.models import User, Category, Service, Provider, Order, OrderEvent, WalletTransaction
from app.services.wallet import add_ledger_entry, wallet_balance_kobo
from app.services.orders import create_customer_order
from app.services.dispatch import dispatch_order, poll_order_status


class AutomaticDispatchTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.user = User(telegram_id=777001, first_name="Test")
        self.category = Category(slug="ads", name="Ads")
        db.session.add_all([self.user, self.category])
        db.session.flush()
        self.provider = Provider(
            name="Test Provider", adapter_type="generic_json",
            endpoint_url="https://api.example.com/orders",
            api_key_env="BOOSTHUB_TEST_KEY", is_enabled=True, timeout_seconds=10,
        )
        db.session.add(self.provider)
        db.session.flush()
        self.service = Service(
            code="AUTO01", name="Automatic campaign", category_id=self.category.id,
            provider_id=self.provider.id, service_type="paid_ad_campaign",
            unit_label="campaign", min_quantity=1, max_quantity=5,
            price_per_unit_kobo=1000, delivery_mode="provider", is_active=True,
        )
        db.session.add(self.service)
        db.session.commit()
        add_ledger_entry(self.user.id, 10000, "test_credit", "auto:funding", "Test funding")
        db.session.commit()
        self.order = create_customer_order(777001, "AUTO01", 1, "https://example.com/post")

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_order_is_submitted_automatically_and_reference_saved(self):
        with patch("app.services.dispatch.submit_provider_order", new=AsyncMock(return_value="PROV-123")):
            result = asyncio.run(dispatch_order(self.order.reference))
        self.assertEqual(result["state"], "submitted")
        self.assertEqual(self.order.status, "processing")
        self.assertEqual(self.order.provider_order_id, "PROV-123")
        self.assertEqual(
            [event.new_status for event in OrderEvent.query.filter_by(order_id=self.order.id).order_by(OrderEvent.id)],
            ["pending", "submitting", "processing"],
        )

    def test_provider_failure_leaves_order_retryable_without_refund(self):
        with patch(
            "app.services.dispatch.submit_provider_order",
            new=AsyncMock(side_effect=TimeoutError()),
        ):
            result = asyncio.run(dispatch_order(self.order.reference))
        self.assertEqual(result["state"], "retry")
        self.assertEqual(self.order.status, "pending")
        self.assertEqual(wallet_balance_kobo(self.user.id), 9000)

    def test_terminal_provider_failure_refunds_once(self):
        with patch(
            "app.services.dispatch.fetch_provider_order_status",
            new=AsyncMock(return_value="failed"),
        ):
            result = asyncio.run(poll_order_status(self.order.reference))
        # A pending order is not polled; first submit it.
        self.assertIsNone(result)
        with patch("app.services.dispatch.submit_provider_order", new=AsyncMock(return_value="PROV-999")):
            asyncio.run(dispatch_order(self.order.reference))
        with patch(
            "app.services.dispatch.fetch_provider_order_status",
            new=AsyncMock(return_value="failed"),
        ):
            result = asyncio.run(poll_order_status(self.order.reference))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(wallet_balance_kobo(self.user.id), 10000)
        self.assertEqual(
            WalletTransaction.query.filter_by(reference=f"provider-refund:{self.order.reference}").count(),
            1,
        )
        self.assertIsNone(asyncio.run(poll_order_status(self.order.reference)))

    def test_disabled_provider_is_not_submitted(self):
        self.provider.is_enabled = False
        db.session.commit()
        result = asyncio.run(dispatch_order(self.order.reference))
        self.assertEqual(result["state"], "unavailable")
        self.assertEqual(self.order.status, "pending")


if __name__ == "__main__":
    unittest.main()
