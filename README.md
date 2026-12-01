# BoostHub

BoostHub is a Telegram-first social media marketing and campaign management platform. It supports legitimate paid advertising, creator placements, content distribution, content production, account audits and marketing services. It does not offer fake followers, likes, views or deceptive engagement.

## Current capabilities

- Telegram customer registration and profiles
- Admin access controlled by the `ADMIN_TELEGRAM_IDS` environment variable
- Categorized, admin-managed service catalogue
- Order creation with destination URL and quantity validation
- Integer-kobo append-only wallet ledger
- Atomic wallet debit and order creation
- Order status history and administrator-managed manual fulfilment
- Refund ledger entries for eligible cancelled, failed or refunded orders
- Admin customer inspection and account suspension controls
- Admin service publishing controls
- Admin platform statistics and audit history
- PostgreSQL health/readiness endpoint

## Telegram commands

Customer:
- `/start`, `/help`, `/profile`
- `/services` — browse active services
- `/order CODE QUANTITY URL` — submit a campaign order
- `/orders` — view recent orders
- `/wallet` — view wallet balance

Administrator (Telegram ID must be in `ADMIN_TELEGRAM_IDS`):
- `/admin` — show administrator commands
- `/admin_stats` — platform overview
- `/admin_orders [status]` — list recent orders
- `/admin_order_details ORDER_REF` — inspect order and status history
- `/admin_order_status ORDER_REF STATUS [NOTE]` — update an order
- `/admin_services` — list all services
- `/admin_service_add CODE | NAME | CATEGORY | TYPE | UNIT | MIN | MAX | PRICE_KOBO | DESCRIPTION`
- `/admin_service_toggle CODE on|off` — publish or disable a service
- `/admin_user TELEGRAM_ID` — inspect a customer
- `/admin_user_status TELEGRAM_ID active|suspend` — control customer access
- `/admin_wallet_adjust TELEGRAM_ID AMOUNT_KOBO REASON` — make a test wallet adjustment
- `/admin_audit [1-20]` — view recent administrator actions

Allowed service types: `paid_ad_campaign`, `creator_placement`, `content_distribution`, `marketing_consultation`, `account_audit`, `content_production`. Amounts are stored as integer kobo (100 kobo = ₦1).

## Beta limitations and safeguards

- Paystack and customer wallet funding are intentionally not enabled yet.
- Orders are queued for manual review. No provider is automatically charged and no external campaign is launched.
- Provider integrations use a generic JSON adapter and remain disabled until an administrator configures a provider and its secret environment variable. Provider order submission is manual and requires an explicit administrator command.
- Do not create services for fake engagement or activity that violates a platform's rules.
- The application currently uses SQLAlchemy `create_all` at startup. Use reviewed migrations before changing existing production table structures.
- Admin actions affecting customers, services, wallets and order status are written to the audit log.

## Provider fulfilment\n\nThe generic provider adapter expects an HTTPS endpoint that accepts a JSON request containing `action`, `service_code`, `order_reference`, `target_url` and `quantity`, authenticated with a Bearer token, and returns JSON containing `order_id`. It sends the order reference as an `Idempotency-Key`. Confirm that the selected provider supports this contract before enabling it. Provider secrets are configured in Render Environment and are never stored in PostgreSQL or shown in Telegram.\n\nAdministrator commands:\n- `/admin_providers` — list configured providers and whether the credential is present\n- `/admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT]` — create a disabled provider\n- `/admin_provider_toggle ID on|off` — enable or disable a provider\n- `/admin_service_provider CODE PROVIDER_ID` — assign a provider to a service\n- `/admin_submit_provider ORDER_REF` — manually submit a pending order\n\nNo provider is configured or activated by default. Do not enable a provider until its API contract and account are verified.\n\n## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN`, `DATABASE_URL` and `ADMIN_TELEGRAM_IDS`.
4. Run `python run.py`.

Never run multiple polling instances with the same Telegram token. Never commit secrets or `.env` files.

## Render: single-service deployment

BoostHub runs as **one Render web service** with the Flask health endpoint and Telegram polling in the same process. Keep the existing build command `pip install -r requirements.txt` and start command `python run.py`. Configure `TELEGRAM_BOT_TOKEN`, `DATABASE_URL` and `ADMIN_TELEGRAM_IDS` in Render Environment. Use the existing managed PostgreSQL database. Do not create a separate Background Worker.
