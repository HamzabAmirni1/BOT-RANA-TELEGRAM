"""Base abstractions and shared catalog for SMS verification providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ServiceInfo:
    code: str
    name: str
    emoji: str
    fivesim_code: str
    sms_activate_code: str


@dataclass(frozen=True)
class CountryOffer:
    country_code: str
    country_name: str
    cost: float
    count: int


@dataclass(frozen=True)
class ActivationOrder:
    order_id: str
    phone_number: str
    cost: float


@dataclass(frozen=True)
class SMSCheckResult:
    status: str  # waiting | received | cancelled
    code: Optional[str] = None
    full_text: Optional[str] = None


class ProviderError(Exception):
    """Raised when an upstream SMS provider request fails."""


# Popular services catalog (unified across providers)
POPULAR_SERVICES: tuple[ServiceInfo, ...] = (
    ServiceInfo("whatsapp", "WhatsApp", "💬", "whatsapp", "wa"),
    ServiceInfo("telegram", "Telegram", "✈️", "telegram", "tg"),
    ServiceInfo("google", "Google / Gmail", "🔍", "google", "go"),
    ServiceInfo("facebook", "Facebook", "📘", "facebook", "fb"),
    ServiceInfo("instagram", "Instagram", "📸", "instagram", "ig"),
    ServiceInfo("tiktok", "TikTok", "🎵", "tiktok", "lf"),
    ServiceInfo("openai", "OpenAI / ChatGPT", "🤖", "openai", "dr"),
    ServiceInfo("discord", "Discord", "🎮", "discord", "ds"),
    ServiceInfo("paypal", "PayPal", "💳", "paypal", "ts"),
    ServiceInfo("amazon", "Amazon", "📦", "amazon", "am"),
    ServiceInfo("twitter", "X / Twitter", "🐦", "twitter", "tw"),
    ServiceInfo("snapchat", "Snapchat", "👻", "snapchat", "fu"),
    ServiceInfo("microsoft", "Microsoft", "🪟", "microsoft", "mm"),
    ServiceInfo("uber", "Uber", "🚗", "uber", "ub"),
    ServiceInfo("netflix", "Netflix", "🎬", "netflix", "nf"),
    ServiceInfo("other", "Other / Any App", "📲", "other", "ot"),
)

SERVICE_BY_CODE: dict[str, ServiceInfo] = {s.code: s for s in POPULAR_SERVICES}


class SMSProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def get_balance(self) -> float:
        """Return provider account balance."""

    @abstractmethod
    async def get_countries_for_service(self, service: ServiceInfo) -> list[CountryOffer]:
        """Return available countries, base cost, and stock count for a service."""

    @abstractmethod
    async def buy_number(
        self, service: ServiceInfo, country_code: str
    ) -> ActivationOrder:
        """Rent a virtual number for the given service and country."""

    @abstractmethod
    async def check_sms(self, provider_order_id: str) -> SMSCheckResult:
        """Poll activation status and return OTP code if arrived."""

    @abstractmethod
    async def cancel_number(self, provider_order_id: str) -> bool:
        """Cancel an active order and request provider refund."""

    async def finish_number(self, provider_order_id: str) -> None:
        """Optionally mark activation completed on provider."""
        return None

    async def close(self) -> None:
        """Release any open HTTP sessions."""
        return None
