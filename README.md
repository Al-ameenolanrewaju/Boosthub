# BoostHub

BoostHub is a Telegram-first social media marketing and campaign management platform. It supports legitimate paid advertising, creator placements, content distribution, content production, account audits and marketing services. It does not offer fake followers, likes, views or deceptive engagement.

## Current capabilities

- Telegram customer registration and profiles
- Admin access controlled by the `ADMIN_TELEGRAM_IDS` environment variable
- Categorized, admin-managed service catalogue
- Order creation with destination URL and quantity validation
- Integer-kobo append-only wallet ledger and wallet history
- Customer order tracking and event timeline
- Administrator-managed manual fulfilment and refunds
- Admin customer inspection, account suspension, service publishing, platform statistics and audit history
- Provider registry with disabled-by-default generic JSON adapters
- Explicit, administrator-triggered provider order submission
- Creator applications, verification and creator profiles
- Campaign task creation from eligible creator-placement and content-distribution orders
- Verified creator assignment, invitation acceptance/decline and proof submission
- Administrator proof review, resubmission after rejection and campaign event history
- PostgreSQL health/readiness endpoint

## Telegram commands

Customer:
- `/start`, `/help`, `/profile`
- `/services` — browse active services by category
- `/service CODE` — view service details, price and quantity limits
- `/order CODE QUANTITY URL` — submit a campaign order
- `/orders` — view recent orders
- `/track ORDER_REF` — view order status and event timeline
- `/wallet` — view wallet balance
- `/wallet_history` — view recent wallet activity

Creator:
- `/creator_apply NAME | PLATFORMS | NICHE | COUNTRY | AUDIENCE_SIZE` — apply for creator verification
- `/creator` — view creator profile and verification status
- `/creator_tasks` — view campaign tasks assigned to you
- `/creator_accept TASK_ID` or `/creator_decline TASK_ID` — respond to an invitation
- `/creator_submit TASK_ID PROOF_URL | NOTES` — submit work for review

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

Creator and campaign administration:
- `/admin_creators` — list creator applications
- `/admin_creator_verify TELEGRAM_ID approve|reject` — verify or reject a creator
- `/admin_campaign_create ORDER_REF | TITLE | INSTRUCTIONS` — create a campaign task from an eligible order
- `/admin_campaign_assign TASK_ID CREATOR_TELEGRAM_ID` — invite a verified creator
- `/admin_campaign_tasks` — inspect the campaign queue
- `/admin_campaign_review TASK_ID approve|reject [NOTE]` — review submitted proof

Provider administration:
- `/admin_providers` — list providers and credential readiness
- `/admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT]` — create a disabled provider
- `/admin_provider_toggle ID on|off` — enable or disable a provider
- `/admin_service_provider CODE PROVIDER_ID` — assign a provider to a service
- `/admin_submit_provider ORDER_REF` — manually submit one pending order

Allowed service types: `paid_ad_campaign`, `creator_placement`, `content_distribution`, `marketing_consultation`, `account_audit`, `content_production`. Amounts are stored as integer kobo (100 kobo = ₦1).

## Creator fulfilment lifecycle

A creator applies and remains pending until an administrator verifies the profile. Only verified creators with active BoostHub accounts can be assigned. An administrator creates a campaign task from an eligible order and sends an invitation to a creator. The creator accepts or declines; accepted work can be submitted with a proof URL. Administrators approve or reject the proof. Rejected work returns to the accepted state for correction and resubmission. Task transitions and administrator reviews are recorded.

Creator rewards and payout processing are not enabled in this phase. Paystack remains disabled. Creator task completion does not automatically change the customer's order status or trigger a provider API call; administrators continue to control order fulfilment separately.

## Provider API contract

The generic adapter expects an HTTPS endpoint that accepts a JSON request containing `action`, `service_code`, `order_reference`, `target_url` and `quantity`, authenticated with a Bearer token, and returns JSON containing `order_id`. It sends the order reference as an `Idempotency-Key`. Confirm that the selected provider supports this contract before enabling it.

Provider credentials are read from Render Environment and are never stored in PostgreSQL or shown in Telegram. Provider records are created disabled. An administrator must enable a provider, assign it to a service, review an order and explicitly run `/admin_submit_provider ORDER_REF`. No order is sent automatically at checkout. No provider is configured or activated by default.

## Beta limitations and safeguards

- Paystack and customer wallet funding are intentionally not enabled yet.
- Creator payout processing is not enabled.
- Orders remain under manual review. No provider is automatically charged.
- Provider submission is a manual external action; verify the provider account, API contract and campaign authorization before use.
- Do not create services for fake engagement or activity that violates a platform's rules.
- The application currently uses SQLAlchemy `create_all` at startup. New creator-network tables are created automatically; use reviewed migrations before changing existing production table structures.
- Admin actions affecting customers, services, wallets, providers, creators and campaign review are written to the audit log.

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN`, `DATABASE_URL` and `ADMIN_TELEGRAM_IDS`.
4. Run `python run.py`.

Never run multiple polling instances with the same Telegram token. Never commit secrets or `.env` files.

## Render: single-service deployment

BoostHub runs as **one Render web service** with the Flask health endpoint and Telegram polling in the same process. Keep the existing build command `pip install -r requirements.txt` and start command `python run.py`. Configure `TELEGRAM_BOT_TOKEN`, `DATABASE_URL`, `ADMIN_TELEGRAM_IDS` and any provider credential environment variables in Render Environment. Use the existing managed PostgreSQL database. Do not create a separate Background Worker.
