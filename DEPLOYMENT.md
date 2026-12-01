# BoostHub deployment

## Single-service architecture

BoostHub runs as one Render web service. The Flask health endpoint, Telegram polling bot and automatic provider monitor run in the same application process. No separate Background Worker is required.

Keep the existing Render service configuration:
- Build command: `pip install -r requirements.txt`
- Start command: `python run.py`
- Instance count: `1`
- Health endpoint: `/health`
- Region: Frankfurt

The existing service and bot use the same PostgreSQL `DATABASE_URL`. Required environment variables are `TELEGRAM_BOT_TOKEN`, `DATABASE_URL` and `ADMIN_TELEGRAM_IDS`.

## Database compatibility

No existing table is altered or dropped. Creator tables and their records remain untouched. The automatic dispatch feature uses the existing orders, services, providers, wallet transactions and order events tables. Startup `db.create_all()` remains compatible.

## Provider configuration

Create a disabled provider using `/admin_provider_add NAME HTTPS_URL API_KEY_ENV [TIMEOUT]`. Add the secret value to Render Environment. Enable the provider with `/admin_provider_toggle ID on`, then connect a service using `/admin_service_provider CODE PROVIDER_ID`. New orders for that service are automatically submitted.

The provider create API must accept HTTPS POST, Bearer authentication, JSON request fields `action`, `service_code`, `order_reference`, `target_url` and `quantity`, and return JSON `order_id`. BoostHub sends `Idempotency-Key` equal to the BoostHub order reference. Provider-side idempotency is mandatory.

Status polling uses HTTPS GET on the create endpoint with `/{provider_order_id}` appended. Return JSON with a string `status`. The bot polls about once per minute. Terminal failure/cancellation results trigger a one-time wallet refund.

Providers are disabled by default. Validate the provider's API contract and your authorisation before enabling it. Secrets must be stored only in Render Environment.

## Official advertising platforms

Direct Meta, TikTok and Google Ads integrations require separate platform-specific OAuth and campaign implementations, ad-account permissions and credentials. The generic JSON provider adapter does not impersonate those APIs. Do not enable direct platform delivery until those requirements are implemented and tested.

## Safe deployment rules

1. Keep exactly one Render instance for Telegram polling.
2. Do not switch the existing service to `gunicorn run_web:app`; that entry point would stop Telegram polling.
3. Do not create a separate Background Worker.
4. Preserve the existing PostgreSQL database and environment variables.
5. Verify deployment and `/health` after each code release.

## Operational note

A free Render web service may sleep after inactivity and interrupt Telegram polling. Continuous bot availability may require an always-on plan.
