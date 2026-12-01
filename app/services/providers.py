"""Safe external-provider adapter with idempotent submission and status polling."""
import ipaddress
import os
import re
from urllib.parse import urlsplit, urlunsplit, quote

import httpx


class ProviderConfigurationError(RuntimeError):
    pass


def validate_provider_endpoint(endpoint_url):
    try:
        parsed = urlsplit((endpoint_url or "").strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError as exc:
        raise ProviderConfigurationError("Provider endpoint URL is invalid.") from exc

    if parsed.scheme != "https" or not host:
        raise ProviderConfigurationError("Provider endpoint must be an HTTPS URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ProviderConfigurationError("Credentials, query strings and fragments must not be embedded in provider URLs.")
    if port not in (None, 443):
        raise ProviderConfigurationError("Provider endpoint must use the standard HTTPS port.")
    if host in {"localhost"} or host.endswith((".localhost", ".local", ".internal", ".test")):
        raise ProviderConfigurationError("Private or local provider hostnames are not allowed.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ProviderConfigurationError("Provider endpoint must use a public DNS hostname.")
    if "." not in host:
        raise ProviderConfigurationError("Provider endpoint must use a fully qualified hostname.")
    return parsed.geturl()


def validate_credential_env_name(name):
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,99}", name or ""):
        raise ProviderConfigurationError("Credential environment variable name is invalid.")
    return name


def _provider_auth(provider):
    if not provider or not provider.is_enabled:
        raise ProviderConfigurationError("This provider is not enabled.")
    if provider.adapter_type != "generic_json":
        raise ProviderConfigurationError("Unsupported provider adapter. Configure a compatible generic_json API.")
    endpoint = validate_provider_endpoint(provider.endpoint_url)
    env_name = validate_credential_env_name(provider.api_key_env)
    api_key = os.getenv(env_name, "").strip()
    if not api_key:
        raise ProviderConfigurationError("The provider credential is not configured in the environment.")
    timeout = max(3, min(int(provider.timeout_seconds or 20), 60))
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    return endpoint, timeout, headers


async def submit_provider_order(provider, order):
    endpoint, timeout, headers = _provider_auth(provider)
    payload = {
        "action": "create_order",
        "service_code": order.service.code,
        "order_reference": order.reference,
        "target_url": order.target_url,
        "quantity": order.quantity,
    }
    headers["Idempotency-Key"] = order.reference
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        response = await client.post(endpoint, json=payload, headers=headers)
        response.raise_for_status()
        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderConfigurationError("Provider returned an invalid JSON response.") from exc

    if not isinstance(data, dict) or data.get("order_id") is None:
        raise ProviderConfigurationError("Provider response did not contain an order_id.")
    provider_order_id = str(data["order_id"]).strip()
    if not provider_order_id or len(provider_order_id) > 120:
        raise ProviderConfigurationError("Provider returned an invalid order_id.")
    return provider_order_id


async def fetch_provider_order_status(provider, provider_order_id):
    endpoint, timeout, headers = _provider_auth(provider)
    status_url = endpoint.rstrip("/") + "/" + quote(str(provider_order_id), safe="")
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        response = await client.get(status_url, headers=headers)
        response.raise_for_status()
        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderConfigurationError("Provider returned an invalid status response.") from exc
    if not isinstance(data, dict) or not isinstance(data.get("status"), str):
        raise ProviderConfigurationError("Provider status response must contain a string status.")
    return data["status"]
