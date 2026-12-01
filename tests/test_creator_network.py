import unittest

from app import create_app
from app.extensions import db
from app.models import User, Category, Service, Order, CreatorProfile, CampaignTask, CampaignSubmission
from app.services.wallet import add_ledger_entry
from app.services.orders import create_customer_order
from app.services.creators import (
    apply_creator, verify_creator, create_campaign_task, assign_campaign_task,
    creator_respond, submit_campaign_proof, review_campaign_submission,
)


class CreatorNetworkTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.customer = User(telegram_id=10001, first_name="Customer")
        self.creator_user = User(telegram_id=10002, first_name="Creator")
        self.category = Category(slug="creator", name="Creator campaigns")
        db.session.add_all([self.customer, self.creator_user, self.category])
        db.session.flush()
        self.service = Service(
            code="CREATOR1", name="Creator placement", category_id=self.category.id,
            service_type="creator_placement", unit_label="placement",
            min_quantity=1, max_quantity=10, price_per_unit_kobo=1000,
            delivery_mode="manual", is_active=True,
        )
        db.session.add(self.service)
        db.session.commit()
        add_ledger_entry(self.customer.id, 5000, "test_credit", "creator:test:funding", "Test funding")
        db.session.commit()
        self.order = create_customer_order(10001, "CREATOR1", 1, "https://example.com/campaign")

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _verified_creator(self):
        apply_creator(10002, "Test Creator", "Instagram, TikTok", "Tech", "Nigeria", 12000)
        verify_creator(10002, "approve", 90001)

    def test_creator_must_be_verified_before_assignment(self):
        task = create_campaign_task(self.order.reference, "Launch post", "Publish approved campaign", 90001)
        with self.assertRaisesRegex(ValueError, "verified"):
            assign_campaign_task(task.id, 10002, 90001)

    def test_complete_assignment_and_proof_review_lifecycle(self):
        self._verified_creator()
        task = create_campaign_task(self.order.reference, "Launch post", "Publish approved campaign", 90001)
        assign_campaign_task(task.id, 10002, 90001)
        creator_respond(task.id, 10002, True)
        submission = submit_campaign_proof(task.id, 10002, "https://example.com/proof", "Published")
        self.assertEqual(task.status, "pending_review")
        reviewed_task, reviewed = review_campaign_submission(task.id, "approve", "Verified", 90001)
        self.assertEqual(reviewed.status, "approved")
        self.assertEqual(reviewed_task.status, "completed")

    def test_rejected_proof_can_be_resubmitted(self):
        self._verified_creator()
        task = create_campaign_task(self.order.reference, "Launch post", "Publish approved campaign", 90001)
        assign_campaign_task(task.id, 10002, 90001)
        creator_respond(task.id, 10002, True)
        submit_campaign_proof(task.id, 10002, "https://example.com/proof")
        review_campaign_submission(task.id, "reject", "Link does not show post", 90001)
        self.assertEqual(task.status, "accepted")
        submit_campaign_proof(task.id, 10002, "https://example.com/proof-v2")
        self.assertEqual(CampaignSubmission.query.filter_by(task_id=task.id).count(), 2)

    def test_changed_verified_profile_requires_reverification(self):
        self._verified_creator()
        profile = CreatorProfile.query.filter_by(user_id=self.creator_user.id).one()
        self.assertEqual(profile.status, "verified")
        apply_creator(10002, "Updated Creator", "Instagram, TikTok", "Tech", "Nigeria", 12000)
        self.assertEqual(profile.status, "pending")

    def test_suspended_creator_cannot_accept_invitation(self):
        self._verified_creator()
        task = create_campaign_task(self.order.reference, "Launch post", "Publish approved campaign", 90001)
        assign_campaign_task(task.id, 10002, 90001)
        self.creator_user.is_active = False
        db.session.commit()
        with self.assertRaisesRegex(ValueError, "active"):
            creator_respond(task.id, 10002, True)

    def test_declined_invitation_returns_to_open_pool(self):
        self._verified_creator()
        task = create_campaign_task(self.order.reference, "Launch post", "Publish approved campaign", 90001)
        assign_campaign_task(task.id, 10002, 90001)
        creator_respond(task.id, 10002, False)
        self.assertEqual(task.status, "open")
        self.assertIsNone(task.creator_id)


if __name__ == "__main__":
    unittest.main()
