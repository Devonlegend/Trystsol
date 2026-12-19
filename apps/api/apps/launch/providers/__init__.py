"""Launch provider registry.

A provider adapter builds an unsigned launch transaction, records provider
metadata and never signs for the founder. Providers are selected per launch from
settings so a deployment can switch without changing callers.
"""

from __future__ import annotations

from django.conf import settings

from .base import LaunchProvider, LaunchProviderError
from .meteora_dbc import MeteoraDBCProvider
from .mock import MockLaunchProvider

_PROVIDERS = {
    "meteora_dbc": MeteoraDBCProvider,
    "mock": MockLaunchProvider,
}


def get_provider(name: str | None = None) -> LaunchProvider:
    provider_name = name or getattr(settings, "LAUNCH_PROVIDER", "meteora_dbc")
    if provider_name == "mock" and getattr(settings, "DJANGO_ENV", "") == "production":
        raise LaunchProviderError(
            "The mock launch provider is disabled in production.", "provider_disabled"
        )
    provider_class = _PROVIDERS.get(provider_name)
    if provider_class is None:
        raise LaunchProviderError(
            f"Unknown launch provider: {provider_name}", "provider_unknown"
        )
    return provider_class()


__all__ = [
    "LaunchProvider",
    "LaunchProviderError",
    "MeteoraDBCProvider",
    "MockLaunchProvider",
    "get_provider",
]
