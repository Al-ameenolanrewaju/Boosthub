# BoostHub

BoostHub is a Telegram-first social media marketing and campaign management bot. The Phase 1 foundation includes registration, customer navigation, profile lookup, administrator allowlisting, and a health endpoint.

The platform is intended for legitimate promotion: paid advertising, creator partnerships, publisher placements, and other authorized marketing campaigns. It does not automate fake followers, likes, views, or deceptive engagement.

## Phase 1
- Telegram bot using python-telegram-bot
- User registration keyed by Telegram numeric ID
- Inline customer menu and profile command
- Admin allowlist via ADMIN_TELEGRAM_IDS
- PostgreSQL via Flask-SQLAlchemy
- Health endpoint at /health
- Environment-based secrets

## Local setup
1. Create and activate a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Set TELEGRAM_BOT_TOKEN, DATABASE_URL, and ADMIN_TELEGRAM_IDS.
5. Run `python run.py`.

The bot uses long polling. Do not run multiple polling instances with the same token.

## Render deployment
Create a Background Worker connected to this repository.
- Build command: `pip install -r requirements.txt`
- Start command: `python run.py`
- Environment variables: TELEGRAM_BOT_TOKEN, DATABASE_URL, ADMIN_TELEGRAM_IDS.

Use a managed PostgreSQL database in production. Never commit `.env` or credentials.

## Database
Phase 1 creates its tables at startup. Introduce Flask-Migrate/Alembic before production schema changes and financial features.

## Not implemented yet
Wallet, payments, live service catalogue, provider routing, campaign fulfillment, referrals, and support tickets are intentionally deferred. The bot does not accept orders or payments in this phase.
