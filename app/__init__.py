from flask import Flask, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

from .config import Config
from .extensions import db

load_dotenv()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    from .models import User, AdminAuditLog  # noqa: F401

    def readiness_response():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({
                "status": "ok",
                "service": "boosthub",
                "database": "connected",
            }), 200
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception("Database readiness check failed.")
            return jsonify({
                "status": "error",
                "service": "boosthub",
                "database": "unavailable",
            }), 503

    @app.get("/")
    def index():
        # Render's default probe requests /. Keep it useful when no custom path is set.
        return readiness_response()

    @app.get("/health")
    def health():
        return readiness_response()

    return app
