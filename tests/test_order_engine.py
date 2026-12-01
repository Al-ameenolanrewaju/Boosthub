import json
import unittest

from app import create_app
from app.extensions import db
from app.models import User, Category, Service, AdminAuditLog
from app.services.wallet import add_ledger_entry, wallet_balance_kobo
from app.services.orders import create_customer_order, update_order_status


class OrderEngineTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.user = User(telegram_id=778899, first_name="Test Customer")
        self.category = Category(slug="campaigns", name="Campaigns")
        db.session.add_all([self.user, self.category])
        db.session.flush()
        self.service = Service(
            code="TEST01", name="Test creator campaign", category_id=self.category.id,
            service_type="creator_placement", unit_label="placement",
            min_quantity=1, max_quantity=10, price_per_unit_kobo=1500,
            delivery_mode="manual", is_active=True,
        )
        db.session.add(self.service)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_order_debits_ledger_and_cancel_refunds(self):
        add_ledger_entry(self.user.id, 10000, "test_credit", "test:credit:1", "Test funding")
        db.session.commit()
        order = create_customer_order(778899, "TEST01", 2, "https://example.com/campaign")
        self.assertEqual(order.total_kobo, 3000)
        self.assertEqual(wallet_balance_kobo(self.user.id), 7000)
        update_order_status(order.reference, "cancelled", "Test cancellation", 778899)
        self.assertEqual(wallet_balance_kobo(self.user.id), 10000)

    def test_admin_order_change_is_audited_with_refund_metadata(self):
        add_ledger_entry(self.user.id, 10000, "test_credit", "test:credit:audit", "Test funding")
        db.session.commit()
        order = create_customer_order(778899, "TEST01", 1, "https://example.com/audit")
        update_order_status(order.reference, "failed", "Provider could not accept campaign", 123456)
        entry = AdminAuditLog.query.filter_by(action="order_status_changed").one()
        details = json.loads(entry.details)
        self.assertEqual(entry.admin_telegram_id, 123456)
        self.assertEqual(details["order_reference"], order.reference)
        self.assertEqual(details["previous_status"], "pending")
        self.assertEqual(details["new_status"], "failed")
        self.assertTrue(details["refund_issued"])
        self.assertEqual(details["refund_kobo"], 1500)

    def test_insufficient_balance_does_not_create_order(self):
        with self.assertRaises(ValueError):
            create_customer_order(778899, "TEST01", 1, "https://example.com/campaign")
        self.assertEqual(wallet_balance_kobo(self.user.id), 0)

    def test_suspended_customer_cannot_place_order(self):
        self.user.is_active = False
        add_ledger_entry(self.user.id, 10000, "test_credit", "test:credit:suspended", "Test funding")
        db.session.commit()
        with self.assertRaisesRegex(ValueError, "inactive"):
            create_customer_order(778899, "TEST01", 1, "https://example.com/campaign")
        self.assertEqual(wallet_balance_kobo(self.user.id), 10000)
        self.assertEqual(self.user.orders.count() if hasattr(self.user, "orders") else 0, 0)

    def test_rejects_non_http_target(self):
        add_ledger_entry(self.user.id, 10000, "test_credit", "test:credit:2", "Test funding")
        db.session.commit()
        with self.assertRaises(ValueError):
            create_customer_order(778899, "TEST01", 1, "javascript:alert(1)")


if __name__ == "__main__":
    unittest.main()
