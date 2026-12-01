import unittest
from unittest.mock import patch

from sqlalchemy.exc import OperationalError

from app import create_app
from app.extensions import db


class HealthEndpointTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_root_confirms_database_connection_for_default_render_probe(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["database"], "connected")

    def test_health_confirms_database_connection(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["database"], "connected")

    def test_health_returns_503_when_database_is_unavailable(self):
        with patch("app.db.session.execute", side_effect=OperationalError(
            "SELECT 1", {}, Exception("database unavailable")
        )):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["database"], "unavailable")


if __name__ == "__main__":
    unittest.main()
