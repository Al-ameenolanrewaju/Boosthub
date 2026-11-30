"""Single-instance Telegram polling worker for BoostHub.

Render worker start command: python run_bot.py
Keep exactly one worker instance. A PostgreSQL advisory lock prevents a
second copy from polling the same Telegram bot token during deploy overlap.
"""
import logging
import os

from sqlalchemy import text

from app import create_app
from app.extensions import db
from app.bot import build_bot

LOCK_ID = 74201926001

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# Telegram API request URLs contain the bot token; never log them.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("boosthub.worker")


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Add it to the worker environment.")

    flask_app = create_app()
    with flask_app.app_context():
        db.create_all()
        engine = db.engine

    # Keep this dedicated connection open for the full polling lifetime.
    # PostgreSQL releases the session-level advisory lock if the process dies.
    lock_connection = engine.connect()
    lock_acquired = False
    try:
        lock_acquired = bool(
            lock_connection.execute(
                text("SELECT pg_try_advisory_lock(:lock_id)"),
                {"lock_id": LOCK_ID},
            ).scalar()
        )
        if not lock_acquired:
            raise RuntimeError(
                "Another BoostHub Telegram worker already holds the polling lock. "
                "This worker will not start a competing getUpdates loop."
            )

        logger.info("Telegram worker acquired the single-instance lock.")
        bot = build_bot(token)
        logger.info("Starting BoostHub Telegram polling.")
        bot.run_polling(allowed_updates=["message", "callback_query"])
    finally:
        if lock_acquired:
            try:
                lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": LOCK_ID},
                )
                logger.info("Telegram worker released the polling lock.")
            except Exception:
                logger.exception("Could not explicitly release Telegram worker lock.")
        lock_connection.close()


if __name__ == "__main__":
    main()
