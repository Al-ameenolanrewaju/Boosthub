from flask import Flask, jsonify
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

    @app.get('/health')
    def health():
        return jsonify({'status': 'ok', 'service': 'boosthub'}), 200
    return app
