# BoostHub deployment

## Service split

BoostHub now has separate process entry points:

- **Web service:** build command `pip install -r requirements.txt`; start command `gunicorn run_web:app`; health-check path `/health`.
- **Telegram background worker:** build command `pip install -r requirements.txt`; start command `python run_bot.py`; instance count must remain **1**.

Both services must use the same PostgreSQL `DATABASE_URL`. The worker also needs the same `TELEGRAM_BOT_TOKEN` and any bot-specific environment variables (including `ADMIN_TELEGRAM_IDS`, if configured). Copy values through the Render dashboard; do not commit secrets.

The worker holds a PostgreSQL session-level advisory lock for the lifetime of polling. If another worker overlaps during a deploy, it exits rather than issuing a competing Telegram `getUpdates` request. PostgreSQL releases the lock automatically if the connection or process dies.

## Safe migration order

1. Create the background worker in the same Render workspace, using this repository and the commands above. Copy the existing service's required environment variables into it.
2. Wait for the worker to start and confirm its logs say it acquired the single-instance lock and started polling.
3. Only then change the existing web service's start command to `gunicorn run_web:app` and set its health-check path to `/health`.
4. Verify the web service returns HTTP 200 from `/health` with `database: connected`, and verify the worker remains running.
5. Keep the worker at one instance. Do not run the old combined `python run.py` process alongside the new worker: the advisory lock protects only workers using `run_bot.py`, not the legacy runner.

The existing `run.py` remains available during the migration so the currently deployed service is not switched to web-only before a worker exists.
