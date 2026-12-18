"""Factory to build the configured SMS provider."""

from __future__ import annotations

from ..config import Config
from .base import SMSProvider
from .demo import DemoProvider
from .fivesim import FiveSimProvider
from .sms_activate import SMSActivateProvider


def create_provider(config: Config) -> SMSProvider:
    provider_name = config.sms_provider.lower()
    if provider_name == "demo":
        return DemoProvider()
    if provider_name == "5sim":
        return FiveSimProvider(api_key=config.sms_api_key)
    if provider_name in {"sms_activate", "sms-activate", "smsactivate"}:
        return SMSActivateProvider(
            api_key=config.sms_api_key, base_url=config.sms_api_base_url
        )
    raise ValueError(
        f"Unsupported SMS_PROVIDER '{config.sms_provider}'. Use demo, 5sim, or sms_activate."
    )
