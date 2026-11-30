# BoostHub

BoostHub is a Telegram-first social media marketing and campaign management bot. It supports legitimate campaigns such as paid advertising, creator placements, content distribution, production and marketing services. It does not offer fake followers, likes, views or deceptive engagement.

## Phase 1
- Telegram registration, profile and admin allowlist
- Flask health endpoint and PostgreSQL foundation

## Phase 2 core engine
- Categorized service catalogue with admin-managed service definitions
- Orders with unique references, quantity and destination validation
- Immutable wallet ledger using integer kobo values
- Atomic wallet debit and order creation in one database transaction
- Order status history and admin status updates
- Admin test-wallet adjustments
- Provider model and generic JSON adapter contract; external fulfilment is not activated until a provider endpoint, credential and API contract are explicitly configured

## Telegram commands
Customer:
- /start, /help, /profile
- /services — browse active catalogue
- /order CODE QUANTITY URL — submit a campaign order
- /orders — view recent orders
- /wallet — view ledger balance

Administrator (Telegram ID must be in ADMIN_TELEGRAM_IDS):
- /admin_services
- /admin_service_add CODE | NAME | CATEGORY | TYPE | UNIT | MIN | MAX | PRICE_KOBO | DESCRIPTION
- /admin_wallet_adjust TELEGRAM_ID AMOUNT_KOBO REASON
- /admin_order_status ORDER_REF STATUS [NOTE]

Allowed service TYPE values: paid_ad_campaign, creator_placement, content_distribution, marketing_consultation, account_audit, content_production. Amounts are stored as integer kobo (100 kobo = ₦1). Never create a service for fake engagement or activity that violates a platform's rules.

## Important beta limitations
- Wallet funding and Paystack are not enabled. The wallet can only be adjusted by an allowlisted administrator for controlled testing.
- Orders are queued for manual review; no provider is automatically charged and no external campaign is launched.
- Refunds are credited to the ledger when an administrator marks an eligible order cancelled, failed or refunded.
- Provider API adapter is a contract scaffold only; each provider must be reviewed and explicitly configured before live calls.
- New tables are created at startup with SQLAlchemy create_all. Use Flask-Migrate/Alembic before any future column alterations or production schema evolution.

## Local setup
1. Create and activate a virtual environment.
2. Install dependencies: pip install -r requirements.txt
3. Copy .env.example to .env and set TELEGRAM_BOT_TOKEN, DATABASE_URL and ADMIN_TELEGRAM_IDS.
4. Run python run.py.

Do not run multiple polling instances with the same Telegram token. Never commit secrets or .env files.

## Render
The service start command is python run.py and the build command is pip install -r requirements.txt. Configure TELEGRAM_BOT_TOKEN, DATABASE_URL and ADMIN_TELEGRAM_IDS in Render Environment. Use managed PostgreSQL for persistent data.
