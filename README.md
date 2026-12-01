# BoostHub

BoostHub is a Telegram-first automated campaign-ordering platform. It routes eligible orders to configured external fulfilment APIs, tracks provider status and returns funds to the customer's internal wallet when a provider reports a terminal failure. Official advertising-platform integrations are designed as a separate authorised adapter layer and must not be enabled until each platform's OAuth credentials, account permissions and API-specific implementation are configured.

BoostHub does not sell fake followers, likes, views or deceptive engagement.

## Current capabilities

- Telegram customer registration and profiles
- Admin access controlled by the `ADMIN_TELEGRAM_IDS` environment variable
- Categorized, admin-managed service catalogue
- Order creation with destination URL and quantity validation
- Integer-kobo append-only wallet ledger and wallet history
- Customer order tracking and event timeline
- Provider registry with disabled-by-default generic JSON adapters
- Automatic provider submission for services assigned to an enabled provider
- Idempotency-key protection for safe retry after ambiguous network failures
- Automatic provider status polling from the existing web process
- Automatic wallet refund when the provider reports a failed or cancelled order
- Admin customer inspection, account suspension, service publishing, platform statistics and audit history
- PostgreSQL health/readiness endpoint

## Telegram commands

Customer:
- `/start`, `/help`, `/profile`
- `/services` — browse active services by category
- `/service CODE` — view service details, price and quantity limits
- `/order CODE QUANTITY URL` — submit an order
- `/orders` — view recent orders
- `/track ORDER_REF` — view order status and provider reference
- `/wallet` — view wallet balance
- `/wallet_history` — view recent wallet ledger activity

Administrator (Telegram ID must be in `ADMIN_TELEGRAM_IDS`):
- `/admin` — show administrator menu
- `/admin_stats` — platform overview
- `/admin_orders [status]` — list recent orders
- `/admin_order_details ORDER_REF` — inspect order and status history
- `/admin_order_status ORDER_REF STATUS [NOTE]` — update an order
- `/admin_services` — list all services
- `/admin_service_add CODE | NAME | CATEGORY | TYPE | UNIT | MIN | MAX | PRICE_KOBO | DESCRIPTION`
- `/admin_service_toggle CODE on|off` — publish or disable a service
- `/admin_user TELEGRAM_ID` — inspect a customer
- `/admin_user_status TELEGRAM_ID active|suspend` — control customer access
- `/admin_wallet_adjust TELEGRAM_ID AMOUNT_KOBO REASON` — make a wallet adjustment
- `/admin_audit [1-20]` — view recent administrator actions
- `/admin_providers` — list providers and credential readiness
- `/admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT]` — create a disabled provider
- `/admin_provider_toggle ID on|off` — enable or disable a provider
- `/admin_service_provider CODE PROVIDER_ID` — assign a provider; new orders are automatically submitted

Allowed service types: `paid_ad_campaign`, `creator_placement`, `content_distribution`, `marketing_consultation`, `account_audit`, `content_production`. Amounts are stored as integer kobo (100 kobo = ₦1). Creator-related historical service codes remain for compatibility; creator fulfilment is not exposed or used by the bot.

## Automatic external-provider contract

Create the provider disabled with `/admin_provider_add`. Put the secret value in Render Environment using the exact variable name supplied to the command. Enable it with `/admin_provider_toggle ID on`, then assign services using `/admin_service_provider CODE PROVIDER_ID`.

The create endpoint must accept HTTPS POST with Bearer authentication and JSON fields `action=create_order`, `service_code`, `order_reference`, `target_url`, and `quantity`. BoostHub sends `Idempotency-Key: ORDER_REFERENCE`; providers must honour this key so retrying after a timeout cannot create duplicate fulfilment. The response must contain a string or numeric `order_id`.

For status polling, the adapter sends HTTPS GET to the create endpoint URL with `/{order_id}` appended. The JSON response must contain a string `status`. Recognised values include pending, queued, accepted, processing, in_progress, running, completed, success, failed, error, cancelled and canceled. Provider status is checked automatically about once per minute. Failed or cancelled orders are refunded to the customer's BoostHub wallet exactly once.

Provider endpoints must use a public DNS hostname, HTTPS on port 443, and must not contain embedded credentials, query strings or fragments. Provider secrets are read from Render Environment and are never stored in PostgreSQL or Telegram. Provider records are created disabled.

## Official advertising APIs

Meta Ads, TikTok Ads and Google Ads require platform-specific OAuth flows, business/ad account identifiers, permissions, campaign/creative configuration and platform-specific API calls. They are not represented as generic JSON providers. Their adapters remain unavailable until the corresponding account access and implementation are configured. Do not enter an ad-platform token as a generic provider key and assume it will work.

## Payment and safety limitations

- Paystack and customer wallet funding remain disabled.
- Customers can only place orders when their internal wallet has sufficient funds.
- No external provider or advertising account is active by default.
- Only configure services and providers you are authorised to use and that comply with the destination platform's rules.
- Do not offer fake engagement or misleading performance claims.
- Existing creator profiles and campaign-task records are preserved in the database. Creator commands and creator assignment/review workflows are no longer registered in the bot.

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN`, `DATABASE_URL` and `ADMIN_TELEGRAM_IDS`.
4. Run `python run.py`.

Never run multiple polling instances with the same Telegram token. Never commit secrets or `.env` files.

## Render: single-service deployment

BoostHub runs as one Render web service with the Flask health endpoint, Telegram polling and provider monitor in the same process. Keep the existing build command `pip install -r requirements.txt` and start command `python run.py`. Configure `TELEGRAM_BOT_TOKEN`, `DATABASE_URL`, `ADMIN_TELEGRAM_IDS` and any provider credential environment variables in Render Environment. Use the existing managed PostgreSQL database. Do not create a separate Background Worker.
