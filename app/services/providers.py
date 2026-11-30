"""Provider adapter contract. Credentials are loaded from environment variables at runtime."""
import os
import httpx

class ProviderConfigurationError(RuntimeError):
    pass

async def submit_provider_order(provider, order):
    if provider.adapter_type != "generic_json":
        raise ProviderConfigurationError("Unsupported provider adapter.")
    api_key = os.getenv(provider.api_key_env, "").strip()
    if not api_key:
        raise ProviderConfigurationError(f"Provider credential {provider.api_key_env} is not configured.")
    payload = {
        "action": "create_order",
        "service_code": order.service.code,
        "order_reference": order.reference,
        "target_url": order.target_url,
        "quantity": order.quantity,
    }
    async with httpx.AsyncClient(timeout=provider.timeout_seconds) as client:
        response = await client.post(
            provider.endpoint_url, json=payload,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        response.raise_for_status()
        data = response.json()
    if not isinstance(data, dict) or not data.get("order_id"):
        raise ProviderConfigurationError("Provider response did not contain order_id.")
    return str(data["order_id"])
