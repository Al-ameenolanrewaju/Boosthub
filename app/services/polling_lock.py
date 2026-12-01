"""PostgreSQL advisory lock for a single Telegram polling process."""
import logging
import time

from sqlalchemy import text

logger = logging.getLogger("boosthub.polling")


def acquire_polling_lock(engine, lock_id, wait_seconds=120, retry_seconds=2):
    """Wait for the PostgreSQL session lock and return its dedicated connection.

    The connection stays open for the full polling lifetime. Session-level locks
    survive transaction commits and are released automatically if the process dies.
    Non-PostgreSQL local development skips the lock.
    """
    if engine.dialect.name != "postgresql":
        logger.warning("PostgreSQL advisory lock skipped for non-PostgreSQL database.")
        return None

    connection = engine.connect()
    deadline = time.monotonic() + max(0, wait_seconds)
    try:
        while True:
            acquired = bool(
                connection.execute(
                    text("SELECT pg_try_advisory_lock(:lock_id)"),
                    {"lock_id": lock_id},
                ).scalar()
            )
            connection.commit()
            if acquired:
                logger.info("Telegram polling lock acquired.")
                return connection
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    "Timed out waiting for the existing Telegram polling process to stop."
                )
            logger.warning("Another BoostHub process is polling; waiting for its lock to release.")
            time.sleep(max(0.1, retry_seconds))
    except Exception:
        connection.close()
        raise


def release_polling_lock(connection, lock_id):
    if connection is None:
        return
    try:
        connection.execute(
            text("SELECT pg_advisory_unlock(:lock_id)"),
            {"lock_id": lock_id},
        )
        connection.commit()
        logger.info("Telegram polling lock released.")
    finally:
        connection.close()
