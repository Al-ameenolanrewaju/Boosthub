# BoostHub deployment

## Single-service architecture

BoostHub is intentionally deployed as **one Render web service**. The Flask health endpoint and Telegram polling bot run together in the existing application process. There is no separate Background Worker.

Keep the existing Render service configuration:

- Build command: `pip install -r requirements.txt`
- Start command: `python run.py`
- Instance count: `1`
- Health endpoint: `/health` (the root `/` also checks database readiness for Render's default probe)
- Region: Frankfurt

The web service and bot use the same PostgreSQL `DATABASE_URL`. The bot also requires `TELEGRAM_BOT_TOKEN` and `ADMIN_TELEGRAM_IDS` (the latter is a comma-separated list of numeric Telegram user IDs).

## Database changes

The creator network adds four new tables: `creator_profiles`, `campaign_tasks`, `campaign_submissions` and `campaign_task_events`. The current startup `db.create_all()` creates these missing tables without altering existing customer, order, wallet or provider tables. No existing production rows are migrated, deleted or rewritten.

## Creator and campaign fulfilment

Creators register through Telegram and require administrator verification before assignment. Campaign tasks are created from existing creator-placement or content-distribution orders. The administrator assigns a verified creator; the creator accepts or declines and submits a proof URL; an administrator reviews the proof. Task events and admin reviews are recorded.

Creator payout processing, Paystack and automatic provider fulfilment remain disabled. Completing a creator task does not automatically mark the customer's order completed.

## Provider secrets and fulfilment

Provider API credentials belong in Render Environment under the exact variable name configured on the provider record. Never put a secret in the endpoint URL, database record, GitHub repository or Telegram command.

Provider records are created disabled. An administrator must enable a provider, assign it to a service, review an order and explicitly run `/admin_submit_provider ORDER_REF`. No order is sent automatically at checkout. The adapter expects an HTTPS generic JSON API with Bearer authentication and an `order_id` response; verify provider compatibility before use.

## Telegram polling lock

The combined service acquires a PostgreSQL session-level advisory lock before starting Telegram polling. During a rolling deployment, the new process waits up to 120 seconds for the previous process to release the lock. Keep exactly one Render instance. If the lock cannot be acquired before the timeout, the new process exits rather than starting a competing `getUpdates` loop.

## Safe deployment rules

1. Do not create a second polling instance with the same Telegram bot token.
2. Do not switch the existing service to `gunicorn run_web:app`; that entry point is Flask-only and would stop Telegram polling.
3. Do not start `run_bot.py` as a separate service; it is retained as an optional future entry point, not part of the current deployment.
4. Preserve the existing PostgreSQL database and environment variables.
5. Verify the deployment and `/health` endpoint after each code release.

## Operational note

A single combined service keeps the infrastructure simple and avoids a separate worker charge. On Render's free web plan, inactivity-related sleeping may interrupt bot availability. Continuous Telegram polling may require a paid always-on web service if uninterrupted operation becomes necessary.
