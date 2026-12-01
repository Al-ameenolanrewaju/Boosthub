import os
import unittest
from types import SimpleNamespace

from app.services.providers import (
    ProviderConfigurationError,
    validate_provider_endpoint,
    validate_credential_env_name,
    submit_provider_order,
)


class ProviderConfigurationTests(unittest.TestCase):
    def test_accepts_https_public_hostname(self):
        self.assertEqual(
            validate_provider_endpoint("https://api.example.com/v1/orders"),
            "https://api.example.com/v1/orders",
        )

    def test_rejects_http_endpoint(self):
        with self.assertRaises(ProviderConfigurationError):
            validate_provider_endpoint("http://api.example.com/orders")

    def test_rejects_local_and_private_endpoints(self):
        for endpoint in (
            "https://localhost/orders",
            "https://admin.local/orders",
            "https://127.0.0.1/orders",
            "https://192.168.1.10/orders",
            "https://api.example.com:8443/orders",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ProviderConfigurationError):
                    validate_provider_endpoint(endpoint)

    def test_rejects_query_strings_and_fragments(self):
        for endpoint in (
            "https://api.example.com/orders?token=secret",
            "https://api.example.com/orders#access",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ProviderConfigurationError):
                    validate_provider_endpoint(endpoint)

    def test_rejects_credentials_embedded_in_endpoint(self):
        with self.assertRaises(ProviderConfigurationError):
            validate_provider_endpoint("https://user:password@api.example.com/orders")

    def test_validates_environment_variable_names(self):
        self.assertEqual(validate_credential_env_name("BOOSTHUB_PROVIDER_KEY"), "BOOSTHUB_PROVIDER_KEY")
        with self.assertRaises(ProviderConfigurationError):
            validate_credential_env_name("api-key")

    def test_disabled_provider_is_never_called(self):
        provider = SimpleNamespace(is_enabled=False, adapter_type="generic_json")
        with self.assertRaises(ProviderConfigurationError):
            import asyncio
            asyncio.run(submit_provider_order(provider, SimpleNamespace()))

    def test_missing_secret_blocks_submission(self):
        name = "BOOSTHUB_TEST_PROVIDER_KEY"
        os.environ.pop(name, None)
        provider = SimpleNamespace(
            is_enabled=True,
            adapter_type="generic_json",
            endpoint_url="https://api.example.com/orders",
            api_key_env=name,
            timeout_seconds=20,
        )
        with self.assertRaisesRegex(ProviderConfigurationError, "credential is not configured"):
            import asyncio
            asyncio.run(submit_provider_order(provider, SimpleNamespace()))


if __name__ == "__main__":
    unittest.main()
